import 'package:flutter_test/flutter_test.dart';
import 'package:swasthyasetu_app/data/models/patient_model.dart';
import 'package:swasthyasetu_app/data/mock/mock_patient_repository.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  const repository = MockPatientRepository();

  PatientModel createPatient({
    String name = 'Synthetic Patient A',
    String? phone,
    DateTime? dateOfBirth,
    int? estimatedAge,
    AgeUnit? ageUnit,
    DateTime? ageRecordedOn,
    bool consent = true,
  }) {
    return PatientModel(
      id: '00000000-0000-4000-8000-000000000002',
      fullName: name,
      phone: phone,
      village: 'Test Village',
      preferredLanguage: 'hi-IN',
      registrationConsent: consent,
      dateOfBirth: dateOfBirth,
      estimatedAge: estimatedAge,
      ageUnit: ageUnit,
      ageRecordedOn: ageRecordedOn,
    );
  }

  group('Patient Model Tests', () {
    test('Patient name converts to JSON correctly', () {
      final patient = createPatient();

      expect(patient.toJson()['full_name'], 'Synthetic Patient A');
    });

    test('Optional phone remains null', () {
      final patient = createPatient();

      expect(patient.toJson()['phone'], isNull);
    });

    test('Preferred language is preserved', () {
      final patient = createPatient();

      expect(patient.toJson()['preferred_language'], 'hi-IN');
    });

    test('Date of birth uses correct format', () {
      final patient = createPatient(dateOfBirth: DateTime(2000, 5, 15));

      expect(patient.toJson()['date_of_birth'], '2000-05-15');
    });

    test('Estimated age converts correctly', () {
      final patient = createPatient(
        estimatedAge: 25,
        ageUnit: AgeUnit.years,
        ageRecordedOn: DateTime(2025, 1, 1),
      );

      final age = patient.toJson()['estimated_age'];

      expect(age['value'], 25);
      expect(age['unit'], 'YEARS');
      expect(age['recorded_on'], '2025-01-01');
    });

    test('Empty patient name is rejected', () {
      final patient = createPatient(name: '');

      expect(() => patient.toJson(), throwsFormatException);
    });

    test('Missing consent is rejected', () {
      final patient = createPatient(consent: false);

      expect(() => patient.toJson(), throwsFormatException);
    });

    test('DOB and estimated age together are rejected', () {
      final patient = createPatient(
        dateOfBirth: DateTime(2000, 1, 1),
        estimatedAge: 25,
        ageUnit: AgeUnit.years,
        ageRecordedOn: DateTime(2025, 1, 1),
      );

      expect(() => patient.toJson(), throwsFormatException);
    });

    test('Negative estimated age is rejected', () {
      final patient = createPatient(
        estimatedAge: -5,
        ageUnit: AgeUnit.years,
        ageRecordedOn: DateTime(2025, 1, 1),
      );

      expect(() => patient.toJson(), throwsFormatException);
    });

    test('Consent decision is GRANTED', () {
      final patient = createPatient();

      final consent = patient.toJson()['registration_consent'];

      expect(consent['decision'], 'GRANTED');
    });
  });

  group('Mock API Tests', () {
    test('Mock registration returns patient number', () async {
      final response = await repository.registerPatient(createPatient());

      expect(response.patientNumber, 'TEST-01-0001');
    });

    test('Mock registration preserves patient name', () async {
      final response = await repository.registerPatient(
        createPatient(name: 'Demo Patient B'),
      );

      expect(response.fullName, 'Demo Patient B');
    });

    test('Mock registration accepts missing phone', () async {
      final response = await repository.registerPatient(createPatient());

      expect(response.phone, isNull);
    });

    test('Mock response contains facility ID', () async {
      final response = await repository.registerPatient(createPatient());

      expect(response.facilityId, isNotEmpty);
    });

    test('Mock response contains consent ID', () async {
      final response = await repository.registerPatient(createPatient());

      expect(response.registrationConsentId, isNotEmpty);
    });

    test('Mock registration preserves language', () async {
      final response = await repository.registerPatient(createPatient());

      expect(response.preferredLanguage, 'hi-IN');
    });

    test('Mock registration rejects missing consent', () async {
      await expectLater(
        repository.registerPatient(createPatient(consent: false)),
        throwsFormatException,
      );
    });
  });
}
