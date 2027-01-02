import 'dart:convert';

import 'package:flutter/services.dart';

import '../../core/config/api_config.dart';
import '../models/patient_model.dart';
import '../models/registration_response.dart';
import '../repositories/patient_repository.dart';

class MockPatientRepository implements PatientRepository {
  const MockPatientRepository();

  @override
  Future<RegistrationResponse> registerPatient(PatientModel patient) async {
    // Validate the registration request
    final requestData = patient.toJson();

    // Load shared synthetic registration fixture
    final jsonString = await rootBundle
        .loadString(ApiConfig.registrationFixture)
        .timeout(ApiConfig.requestTimeout);

    final fixture = jsonDecode(jsonString) as Map<String, dynamic>;

    // Verify fixture identity
    if (fixture['id'] != 'P2-08') {
      throw const FormatException('Invalid registration fixture');
    }

    final response = fixture['response'] as Map<String, dynamic>;

    // Expected registration success status
    if (response['status'] != 201) {
      throw const FormatException('Unexpected registration response');
    }

    final responseBody = Map<String, dynamic>.from(
      response['body'] as Map<String, dynamic>,
    );

    // Use form details for the synthetic preview
    responseBody['full_name'] = requestData['full_name'];
    responseBody['phone'] = requestData['phone'];
    responseBody['sex'] = requestData['sex'];

    responseBody['preferred_language'] = requestData['preferred_language'];

    // Avoid showing unrelated fixture details
    responseBody.remove('date_of_birth');
    responseBody.remove('village');

    if (requestData.containsKey('date_of_birth')) {
      responseBody['date_of_birth'] = requestData['date_of_birth'];
    }

    if (requestData.containsKey('village')) {
      responseBody['village'] = requestData['village'];
    }

    // Parse synthetic response
    return RegistrationResponse.fromJson(responseBody);
  }
}
