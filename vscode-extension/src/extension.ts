import * as vscode from 'vscode';
import axios from 'axios';
import WebSocket from 'ws';

interface ComplexityAnalysis {
    complexity_level: string;
    should_consult: boolean;
    confidence: number;
    reasons: string[];
}

interface ConsultationResult {
    consensus: string;
    confidence: number;
    execution_time: number;
}

export function activate(context: vscode.ExtensionContext) {
    console.log('Claude Codex Consultation Extension Activated');

    // Initialize status bar
    const statusBarItem = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Right, 100);
    statusBarItem.text = '$(sync) Consultation Ready';
    statusBarItem.tooltip = 'Claude Code + Codex MCP Consultation';
    statusBarItem.command = 'consultation.dashboard';
    statusBarItem.show();

    // WebSocket connection for real-time updates
    let ws: WebSocket | null = null;
    const apiEndpoint = vscode.workspace.getConfiguration('consultation').get('apiEndpoint', 'http://localhost:8000');

    function connectWebSocket() {
        try {
            ws = new WebSocket(`${apiEndpoint.replace('http', 'ws')}/ws`);

            ws.on('open', () => {
                console.log('WebSocket connected');
                statusBarItem.text = '$(check) Consultation Connected';
            });

            ws.on('message', (data: string) => {
                const message = JSON.parse(data);
                if (message.type === 'consultation_update') {
                    vscode.window.showInformationMessage(
                        `Consultation Update: ${message.status} (${(message.confidence * 100).toFixed(1)}% confidence)`
                    );
                }
            });

            ws.on('close', () => {
                statusBarItem.text = '$(warning) Consultation Disconnected';
                setTimeout(connectWebSocket, 5000); // Reconnect after 5 seconds
            });
        } catch (error) {
            console.error('WebSocket connection failed:', error);
        }
    }

    connectWebSocket();

    // Command: Analyze Task Complexity
    const analyzeCommand = vscode.commands.registerCommand('consultation.analyze', async () => {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            vscode.window.showWarningMessage('No active editor found');
            return;
        }

        const document = editor.document;
        const selection = editor.selection;
        const text = selection.isEmpty ? document.getText() : document.getText(selection);

        statusBarItem.text = '$(sync~spin) Analyzing...';

        try {
            const response = await axios.post(`${apiEndpoint}/api/analyze`, {
                task: text.substring(0, 1000), // Limit to first 1000 chars
                context: {
                    language: document.languageId,
                    lines: document.lineCount,
                    file: document.fileName
                }
            });

            const analysis: ComplexityAnalysis = response.data;

            const panel = vscode.window.createWebviewPanel(
                'complexityAnalysis',
                'Complexity Analysis',
                vscode.ViewColumn.Two,
                { enableScripts: true }
            );

            panel.webview.html = getAnalysisWebviewContent(analysis);

            if (analysis.should_consult) {
                const action = await vscode.window.showInformationMessage(
                    `Complexity: ${analysis.complexity_level} - Consultation recommended`,
                    'Run Consultation',
                    'Ignore'
                );

                if (action === 'Run Consultation') {
                    vscode.commands.executeCommand('consultation.consult');
                }
            } else {
                vscode.window.showInformationMessage(
                    `Complexity: ${analysis.complexity_level} - No consultation needed`
                );
            }

            statusBarItem.text = '$(check) Analysis Complete';
        } catch (error: any) {
            vscode.window.showErrorMessage(`Analysis failed: ${error.message}`);
            statusBarItem.text = '$(error) Analysis Failed';
        }
    });

    // Command: Run Consultation
    const consultCommand = vscode.commands.registerCommand('consultation.consult', async () => {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            vscode.window.showWarningMessage('No active editor found');
            return;
        }

        const document = editor.document;
        const selection = editor.selection;
        const text = selection.isEmpty ? document.getText() : document.getText(selection);

        statusBarItem.text = '$(sync~spin) Consulting...';

        const progressOptions: vscode.ProgressOptions = {
            location: vscode.ProgressLocation.Notification,
            title: 'Running Claude Code + Codex MCP Consultation',
            cancellable: true
        };

        vscode.window.withProgress(progressOptions, async (progress, token) => {
            progress.report({ increment: 0, message: 'Initializing...' });

            try {
                const response = await axios.post(`${apiEndpoint}/api/consult`, {
                    task: text.substring(0, 5000), // Limit to 5000 chars
                    mode: vscode.workspace.getConfiguration('consultation').get('analysisMode'),
                    context: {
                        language: document.languageId,
                        file: document.fileName
                    }
                }, {
                    onDownloadProgress: (progressEvent) => {
                        const percentCompleted = Math.round((progressEvent.loaded * 100) / (progressEvent.total || 100));
                        progress.report({
                            increment: percentCompleted - (progress as any).value || 0,
                            message: `Processing... ${percentCompleted}%`
                        });
                    },
                    cancelToken: new axios.CancelToken((cancel) => {
                        token.onCancellationRequested(() => cancel('User cancelled'));
                    })
                });

                const result: ConsultationResult = response.data;

                // Create output channel
                const outputChannel = vscode.window.createOutputChannel('Consultation Results');
                outputChannel.appendLine('='.repeat(60));
                outputChannel.appendLine('Claude Code + Codex MCP Consultation Results');
                outputChannel.appendLine('='.repeat(60));
                outputChannel.appendLine(`Confidence: ${(result.confidence * 100).toFixed(1)}%`);
                outputChannel.appendLine(`Execution Time: ${result.execution_time.toFixed(2)}s`);
                outputChannel.appendLine('');
                outputChannel.appendLine('Consensus:');
                outputChannel.appendLine('-'.repeat(40));
                outputChannel.appendLine(result.consensus);
                outputChannel.show();

                vscode.window.showInformationMessage(
                    `Consultation complete! Confidence: ${(result.confidence * 100).toFixed(1)}%`
                );

                statusBarItem.text = '$(check) Consultation Complete';
            } catch (error: any) {
                if (axios.isCancel(error)) {
                    vscode.window.showWarningMessage('Consultation cancelled');
                } else {
                    vscode.window.showErrorMessage(`Consultation failed: ${error.message}`);
                }
                statusBarItem.text = '$(error) Consultation Failed';
            }

            progress.report({ increment: 100, message: 'Complete' });
        });
    });

    // Command: Open Dashboard
    const dashboardCommand = vscode.commands.registerCommand('consultation.dashboard', () => {
        const panel = vscode.window.createWebviewPanel(
            'consultationDashboard',
            'Consultation Dashboard',
            vscode.ViewColumn.One,
            {
                enableScripts: true,
                retainContextWhenHidden: true
            }
        );

        panel.webview.html = getDashboardWebviewContent(apiEndpoint);
    });

    // Command: Quick Analysis
    const quickAnalysisCommand = vscode.commands.registerCommand('consultation.quickAnalysis', async () => {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            vscode.window.showWarningMessage('No active editor found');
            return;
        }

        const selection = editor.selection;
        if (selection.isEmpty) {
            vscode.window.showWarningMessage('Please select some code to analyze');
            return;
        }

        const text = editor.document.getText(selection);

        try {
            const response = await axios.post(`${apiEndpoint}/api/analyze`, {
                task: text,
                quick: true
            });

            const analysis: ComplexityAnalysis = response.data;

            // Show inline decoration
            const decorationType = vscode.window.createTextEditorDecorationType({
                after: {
                    contentText: ` 📊 ${analysis.complexity_level} (${(analysis.confidence * 100).toFixed(0)}%)`,
                    color: getComplexityColor(analysis.complexity_level)
                }
            });

            editor.setDecorations(decorationType, [selection]);

            // Clear decoration after 10 seconds
            setTimeout(() => {
                decorationType.dispose();
            }, 10000);

        } catch (error: any) {
            vscode.window.showErrorMessage(`Quick analysis failed: ${error.message}`);
        }
    });

    // File watcher for automatic analysis
    if (vscode.workspace.getConfiguration('consultation').get('autoTrigger')) {
        const watcher = vscode.workspace.createFileSystemWatcher('**/*.{py,js,ts,java,cpp,go}');

        watcher.onDidChange(async (uri) => {
            const document = await vscode.workspace.openTextDocument(uri);
            const text = document.getText();

            // Simple heuristic: check file size and complexity indicators
            if (text.length > 1000 && containsComplexityIndicators(text)) {
                statusBarItem.text = '$(warning) Complex changes detected';
                statusBarItem.backgroundColor = new vscode.ThemeColor('statusBarItem.warningBackground');

                setTimeout(() => {
                    statusBarItem.text = '$(check) Consultation Ready';
                    statusBarItem.backgroundColor = undefined;
                }, 5000);
            }
        });

        context.subscriptions.push(watcher);
    }

    // Register all commands and disposables
    context.subscriptions.push(
        analyzeCommand,
        consultCommand,
        dashboardCommand,
        quickAnalysisCommand,
        statusBarItem
    );
}

function getComplexityColor(level: string): string {
    switch (level) {
        case 'TRIVIAL': return '#00ff00';
        case 'SIMPLE': return '#80ff00';
        case 'MODERATE': return '#ffff00';
        case 'COMPLEX': return '#ff8000';
        case 'CRITICAL': return '#ff0000';
        default: return '#ffffff';
    }
}

function containsComplexityIndicators(text: string): boolean {
    const indicators = [
        /class\s+\w+/g,
        /async\s+function/g,
        /Promise\./g,
        /try\s*{/g,
        /catch\s*\(/g,
        /for\s*\(/g,
        /while\s*\(/g,
        /if\s*\(/g
    ];

    let count = 0;
    for (const indicator of indicators) {
        const matches = text.match(indicator);
        if (matches) {
            count += matches.length;
        }
    }

    return count > 20; // Threshold for complexity
}

function getAnalysisWebviewContent(analysis: ComplexityAnalysis): string {
    return `<!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Complexity Analysis</title>
        <style>
            body {
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
                padding: 20px;
                background: var(--vscode-editor-background);
                color: var(--vscode-editor-foreground);
            }
            .complexity-badge {
                display: inline-block;
                padding: 5px 10px;
                border-radius: 3px;
                font-weight: bold;
                background: ${getComplexityColor(analysis.complexity_level)};
                color: #000;
            }
            .metric {
                margin: 10px 0;
                padding: 10px;
                background: var(--vscode-editor-inactiveSelectionBackground);
                border-radius: 5px;
            }
            .reasons {
                list-style-type: none;
                padding: 0;
            }
            .reasons li {
                padding: 5px 0;
                border-left: 3px solid var(--vscode-editor-selectionBackground);
                padding-left: 10px;
                margin: 5px 0;
            }
        </style>
    </head>
    <body>
        <h1>Complexity Analysis Results</h1>

        <div class="metric">
            <h2>Complexity Level</h2>
            <span class="complexity-badge">${analysis.complexity_level}</span>
        </div>

        <div class="metric">
            <h2>Consultation Recommendation</h2>
            <p>${analysis.should_consult ? '✅ Recommended' : '❌ Not Required'}</p>
        </div>

        <div class="metric">
            <h2>Confidence</h2>
            <p>${(analysis.confidence * 100).toFixed(1)}%</p>
        </div>

        <div class="metric">
            <h2>Reasons</h2>
            <ul class="reasons">
                ${analysis.reasons.map(r => `<li>${r}</li>`).join('')}
            </ul>
        </div>
    </body>
    </html>`;
}

function getDashboardWebviewContent(apiEndpoint: string): string {
    return `<!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Consultation Dashboard</title>
        <style>
            body {
                margin: 0;
                padding: 0;
                overflow: hidden;
            }
            iframe {
                width: 100vw;
                height: 100vh;
                border: none;
            }
        </style>
    </head>
    <body>
        <iframe src="${apiEndpoint}" title="Consultation Dashboard"></iframe>
    </body>
    </html>`;
}

export function deactivate() {
    console.log('Claude Codex Consultation Extension Deactivated');
}