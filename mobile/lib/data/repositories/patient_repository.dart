import '../models/patient_model.dart';
import '../models/registration_response.dart';

abstract interface class PatientRepository {
  Future<RegistrationResponse> registerPatient(PatientModel patient);
}
