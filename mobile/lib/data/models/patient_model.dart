enum AgeUnit { days, weeks, months, years }

class PatientModel {
  final String id;
  final String fullName;
  final String? phone;
  final String? village;

  final DateTime? dateOfBirth;
  final int? estimatedAge;
  final AgeUnit? ageUnit;
  final DateTime? ageRecordedOn;

  final String sex;
  final String preferredLanguage;

  final String? guardianName;
  final String? guardianPhone;

  final bool isAssisted;
  final bool registrationConsent;

  const PatientModel({
    required this.id,
    required this.fullName,
    required this.preferredLanguage,
    required this.registrationConsent,
    this.phone,
    this.village,
    this.dateOfBirth,
    this.estimatedAge,
    this.ageUnit,
    this.ageRecordedOn,
    this.sex = 'UNKNOWN',
    this.guardianName,
    this.guardianPhone,
    this.isAssisted = true,
  });

  // Convert date to YYYY-MM-DD format
  String _formatDate(DateTime date) {
    return date.toIso8601String().split('T').first;
  }

  // Prepare synthetic registration request
  Map<String, dynamic> toJson() {
    if (fullName.trim().isEmpty) {
      throw const FormatException('Patient name is required');
    }

    if (!registrationConsent) {
      throw const FormatException('Registration consent is required');
    }

    final hasEstimate =
        estimatedAge != null || ageUnit != null || ageRecordedOn != null;

    if (dateOfBirth != null && hasEstimate) {
      throw const FormatException(
        'Provide either date of birth or estimated age',
      );
    }

    if (hasEstimate &&
        (estimatedAge == null || ageUnit == null || ageRecordedOn == null)) {
      throw const FormatException('Incomplete estimated age');
    }

    if (estimatedAge != null && estimatedAge! < 0) {
      throw const FormatException('Age cannot be negative');
    }

    final today = _formatDate(DateTime.now());

    if (dateOfBirth != null && _formatDate(dateOfBirth!).compareTo(today) > 0) {
      throw const FormatException('Date of birth cannot be in the future');
    }

    if (ageRecordedOn != null &&
        _formatDate(ageRecordedOn!).compareTo(today) > 0) {
      throw const FormatException('Age recording date cannot be in the future');
    }

    return {
      'id': id,
      'full_name': fullName.trim(),
      'phone': phone,
      'sex': sex,
      'preferred_language': preferredLanguage,

      if (village != null) 'village': village!.trim(),

      if (dateOfBirth != null) 'date_of_birth': _formatDate(dateOfBirth!),

      if (hasEstimate)
        'estimated_age': {
          'value': estimatedAge,
          'unit': ageUnit!.name.toUpperCase(),
          'recorded_on': _formatDate(ageRecordedOn!),
        },

      if (guardianName != null) 'guardian_name': guardianName!.trim(),

      if (guardianPhone != null) 'guardian_phone': guardianPhone,

      // Phase 1 synthetic consent example
      'registration_consent': {
        'decision': 'GRANTED',
        'policy_version': 'demo-1',
        'language_code': preferredLanguage,
        'given_by': 'PATIENT',
        'consent_method': isAssisted ? 'ASSISTED_CONFIRMATION' : 'TAP',
      },
    };
  }
}
