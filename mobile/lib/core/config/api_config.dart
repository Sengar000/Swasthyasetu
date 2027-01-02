abstract final class ApiConfig {
  // Phase 1 uses mock services only
  static const bool useMockApi = true;

  // Future backend configuration
  static const String baseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: '',
  );

  // Registration endpoint
  static const String patientRegistrationEndpoint = '/api/v1/patients/';

  // Shared synthetic fixture
  static const String registrationFixture = 'assets/mock/registration.json';

  // Registration request timeout
  static const Duration requestTimeout = Duration(seconds: 15);
}
