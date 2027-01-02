class RegistrationResponse {
  final String id;
  final String facilityId;
  final String patientNumber;
  final String fullName;
  final String? phone;
  final String? village;
  final DateTime? dateOfBirth;
  final String preferredLanguage;
  final String sex;
  final bool accountLinked;
  final int version;
  final DateTime updatedAt;
  final String registrationConsentId;

  const RegistrationResponse({
    required this.id,
    required this.facilityId,
    required this.patientNumber,
    required this.fullName,
    this.phone,
    this.village,
    this.dateOfBirth,
    required this.preferredLanguage,
    required this.sex,
    required this.accountLinked,
    required this.version,
    required this.updatedAt,
    required this.registrationConsentId,
  });

  // Convert API response into a Dart object
  factory RegistrationResponse.fromJson(Map<String, dynamic> json) {
    return RegistrationResponse(
      id: json['id'] as String,
      facilityId: json['facility_id'] as String,
      patientNumber: json['patient_number'] as String,
      fullName: json['full_name'] as String,
      phone: json['phone'] as String?,
      village: json['village'] as String?,

      dateOfBirth: json['date_of_birth'] == null
          ? null
          : DateTime.parse(json['date_of_birth'] as String),

      preferredLanguage: json['preferred_language'] as String,

      sex: json['sex'] as String,

      accountLinked: json['account_linked'] as bool,

      version: json['version'] as int,

      updatedAt: DateTime.parse(json['updated_at'] as String),

      registrationConsentId: json['registration_consent_id'] as String,
    );
  }

  // Convert Dart object back into JSON
  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'facility_id': facilityId,
      'patient_number': patientNumber,
      'full_name': fullName,
      'phone': phone,
      if (village != null) 'village': village,
      if (dateOfBirth != null)
        'date_of_birth': dateOfBirth!.toIso8601String().split('T').first,
      'preferred_language': preferredLanguage,
      'sex': sex,
      'account_linked': accountLinked,
      'version': version,
      'updated_at': updatedAt.toUtc().toIso8601String(),
      'registration_consent_id': registrationConsentId,
    };
  }
}
