abstract final class Validators {
  // Patient name validation
  static String? validateName(String? value, {required bool isHindi}) {
    if (value == null || value.trim().isEmpty) {
      return isHindi ? 'कृपया पूरा नाम दर्ज करें' : 'Please enter full name';
    }

    if (value.trim().length > 150) {
      return isHindi
          ? 'नाम 150 अक्षरों से अधिक नहीं होना चाहिए'
          : 'Name cannot exceed 150 characters';
    }

    return null;
  }

  // Optional phone number validation
  static String? validatePhone(String? value, {required bool isHindi}) {
    if (value == null || value.trim().isEmpty) {
      return null;
    }

    final phone = value.trim();

    if (phone.length > 16 || !RegExp(r'^\+?[0-9]+$').hasMatch(phone)) {
      return isHindi
          ? 'कृपया सही फ़ोन नंबर दर्ज करें'
          : 'Please enter a valid phone number';
    }

    return null;
  }

  // Village validation
  static String? validateVillage(String? value, {required bool isHindi}) {
    if (value == null || value.trim().isEmpty) {
      return null;
    }

    if (value.trim().length > 120) {
      return isHindi
          ? 'गाँव का नाम 120 अक्षरों से अधिक नहीं होना चाहिए'
          : 'Village cannot exceed 120 characters';
    }

    return null;
  }

  // Estimated age validation
  static String? validateAge(String? value, {required bool isHindi}) {
    if (value == null || value.trim().isEmpty) {
      return isHindi
          ? 'कृपया अनुमानित उम्र दर्ज करें'
          : 'Please enter estimated age';
    }

    final age = int.tryParse(value.trim());

    if (age == null || age < 0) {
      return isHindi ? 'कृपया सही उम्र दर्ज करें' : 'Please enter a valid age';
    }

    return null;
  }

  // Date of birth validation
  static String? validateDateOfBirth(DateTime? date, {required bool isHindi}) {
    if (date == null) {
      return isHindi ? 'कृपया जन्म तिथि चुनें' : 'Please select date of birth';
    }

    final now = DateTime.now();
    final today = DateTime(now.year, now.month, now.day);
    final selectedDate = DateTime(date.year, date.month, date.day);

    if (selectedDate.isAfter(today)) {
      return isHindi
          ? 'जन्म तिथि भविष्य की नहीं हो सकती'
          : 'Date of birth cannot be in the future';
    }

    return null;
  }

  // Optional guardian name validation
  static String? validateGuardianName(String? value, {required bool isHindi}) {
    if (value == null || value.trim().isEmpty) {
      return null;
    }

    if (value.trim().length > 150) {
      return isHindi
          ? 'अभिभावक का नाम बहुत लंबा है'
          : 'Guardian name cannot exceed 150 characters';
    }

    return null;
  }

  // Registration consent validation
  static String? validateConsent(bool? value, {required bool isHindi}) {
    if (value != true) {
      return isHindi
          ? 'पंजीकरण के लिए सहमति आवश्यक है'
          : 'Consent is required for registration';
    }

    return null;
  }
}
