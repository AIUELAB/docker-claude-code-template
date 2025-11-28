import XCTest
@testable import MyApp

@MainActor
final class AuthViewModelTests: XCTestCase {
    var sut: AuthViewModel!
    var mockAuthService: MockAuthService!

    override func setUp() {
        super.setUp()
        mockAuthService = MockAuthService()
        sut = AuthViewModel(authService: mockAuthService)
    }

    override func tearDown() {
        sut = nil
        mockAuthService = nil
        super.tearDown()
    }

    // MARK: - Initial State

    func testInitialState() {
        XCTAssertTrue(sut.email.isEmpty)
        XCTAssertTrue(sut.password.isEmpty)
        XCTAssertTrue(sut.confirmPassword.isEmpty)
        XCTAssertFalse(sut.isLoading)
        XCTAssertNil(sut.errorMessage)
        XCTAssertNil(sut.successMessage)
    }

    // MARK: - Validation Tests

    func testEmailValidation_ValidEmail() {
        sut.email = "test@example.com"
        XCTAssertTrue(sut.isEmailValid)
    }

    func testEmailValidation_InvalidEmail_NoAt() {
        sut.email = "testexample.com"
        XCTAssertFalse(sut.isEmailValid)
    }

    func testEmailValidation_InvalidEmail_NoDot() {
        sut.email = "test@examplecom"
        XCTAssertFalse(sut.isEmailValid)
    }

    func testPasswordValidation_ValidPassword() {
        sut.password = "password123"
        XCTAssertTrue(sut.isPasswordValid)
    }

    func testPasswordValidation_TooShort() {
        sut.password = "12345"
        XCTAssertFalse(sut.isPasswordValid)
    }

    func testPasswordValidation_MinimumLength() {
        sut.password = "123456"
        XCTAssertTrue(sut.isPasswordValid)
    }

    func testPasswordsMatch() {
        sut.password = "password123"
        sut.confirmPassword = "password123"
        XCTAssertTrue(sut.doPasswordsMatch)
    }

    func testPasswordsDoNotMatch() {
        sut.password = "password123"
        sut.confirmPassword = "password456"
        XCTAssertFalse(sut.doPasswordsMatch)
    }

    func testCanSignIn_Valid() {
        sut.email = "test@example.com"
        sut.password = "password123"
        XCTAssertTrue(sut.canSignIn)
    }

    func testCanSignIn_InvalidEmail() {
        sut.email = "invalid"
        sut.password = "password123"
        XCTAssertFalse(sut.canSignIn)
    }

    func testCanSignIn_InvalidPassword() {
        sut.email = "test@example.com"
        sut.password = "12345"
        XCTAssertFalse(sut.canSignIn)
    }

    func testCanSignUp_Valid() {
        sut.email = "test@example.com"
        sut.password = "password123"
        sut.confirmPassword = "password123"
        XCTAssertTrue(sut.canSignUp)
    }

    func testCanSignUp_PasswordMismatch() {
        sut.email = "test@example.com"
        sut.password = "password123"
        sut.confirmPassword = "differentpassword"
        XCTAssertFalse(sut.canSignUp)
    }

    // MARK: - Sign In Tests

    func testSignIn_Success() async {
        // Given
        sut.email = "test@example.com"
        sut.password = "password123"

        // When
        await sut.signIn()

        // Then
        XCTAssertEqual(mockAuthService.signInCallCount, 1)
        XCTAssertEqual(mockAuthService.lastSignInEmail, "test@example.com")
        XCTAssertEqual(mockAuthService.lastSignInPassword, "password123")
        XCTAssertNil(sut.errorMessage)
        XCTAssertTrue(sut.email.isEmpty) // Fields should be cleared
    }

    func testSignIn_Failure() async {
        // Given
        sut.email = "test@example.com"
        sut.password = "password123"
        mockAuthService.shouldFailSignIn = true

        // When
        await sut.signIn()

        // Then
        XCTAssertEqual(mockAuthService.signInCallCount, 1)
        XCTAssertNotNil(sut.errorMessage)
        XCTAssertEqual(sut.errorMessage, "Mock sign in failed")
    }

    func testSignIn_InvalidCredentials() async {
        // Given - invalid email
        sut.email = "invalid"
        sut.password = "password123"

        // When
        await sut.signIn()

        // Then
        XCTAssertEqual(mockAuthService.signInCallCount, 0)
        XCTAssertNotNil(sut.errorMessage)
    }

    // MARK: - Sign Up Tests

    func testSignUp_Success() async {
        // Given
        sut.email = "test@example.com"
        sut.password = "password123"
        sut.confirmPassword = "password123"

        // When
        await sut.signUp()

        // Then
        XCTAssertEqual(mockAuthService.signUpCallCount, 1)
        XCTAssertEqual(mockAuthService.lastSignUpEmail, "test@example.com")
        XCTAssertEqual(mockAuthService.lastSignUpPassword, "password123")
        XCTAssertNil(sut.errorMessage)
        XCTAssertNotNil(sut.successMessage)
    }

    func testSignUp_Failure() async {
        // Given
        sut.email = "test@example.com"
        sut.password = "password123"
        sut.confirmPassword = "password123"
        mockAuthService.shouldFailSignUp = true

        // When
        await sut.signUp()

        // Then
        XCTAssertEqual(mockAuthService.signUpCallCount, 1)
        XCTAssertNotNil(sut.errorMessage)
        XCTAssertNil(sut.successMessage)
    }

    func testSignUp_PasswordMismatch() async {
        // Given
        sut.email = "test@example.com"
        sut.password = "password123"
        sut.confirmPassword = "differentpassword"

        // When
        await sut.signUp()

        // Then
        XCTAssertEqual(mockAuthService.signUpCallCount, 0)
        XCTAssertEqual(sut.errorMessage, "Passwords do not match.")
    }

    func testSignUp_InvalidCredentials() async {
        // Given - password too short
        sut.email = "test@example.com"
        sut.password = "12345"
        sut.confirmPassword = "12345"

        // When
        await sut.signUp()

        // Then
        XCTAssertEqual(mockAuthService.signUpCallCount, 0)
        XCTAssertNotNil(sut.errorMessage)
    }

    // MARK: - Reset Password Tests

    func testResetPassword_Success() async {
        // Given
        sut.email = "test@example.com"

        // When
        await sut.resetPassword()

        // Then
        XCTAssertEqual(mockAuthService.resetPasswordCallCount, 1)
        XCTAssertEqual(mockAuthService.lastResetPasswordEmail, "test@example.com")
        XCTAssertNil(sut.errorMessage)
        XCTAssertNotNil(sut.successMessage)
    }

    func testResetPassword_Failure() async {
        // Given
        sut.email = "test@example.com"
        mockAuthService.shouldFailResetPassword = true

        // When
        await sut.resetPassword()

        // Then
        XCTAssertEqual(mockAuthService.resetPasswordCallCount, 1)
        XCTAssertNotNil(sut.errorMessage)
        XCTAssertNil(sut.successMessage)
    }

    func testResetPassword_InvalidEmail() async {
        // Given
        sut.email = "invalid"

        // When
        await sut.resetPassword()

        // Then
        XCTAssertEqual(mockAuthService.resetPasswordCallCount, 0)
        XCTAssertNotNil(sut.errorMessage)
    }

    // MARK: - Helper Method Tests

    func testClearFields() {
        // Given
        sut.email = "test@example.com"
        sut.password = "password"
        sut.confirmPassword = "password"

        // When
        sut.clearFields()

        // Then
        XCTAssertTrue(sut.email.isEmpty)
        XCTAssertTrue(sut.password.isEmpty)
        XCTAssertTrue(sut.confirmPassword.isEmpty)
    }

    func testClearMessages() async {
        // Given - create some messages
        sut.email = "test@example.com"
        sut.password = "password123"
        sut.confirmPassword = "password123"
        await sut.signUp()

        // Verify we have a success message
        XCTAssertNotNil(sut.successMessage)

        // When
        sut.clearMessages()

        // Then
        XCTAssertNil(sut.errorMessage)
        XCTAssertNil(sut.successMessage)
    }
}
