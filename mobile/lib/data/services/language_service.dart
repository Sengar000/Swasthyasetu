import 'package:shared_preferences/shared_preferences.dart';

class LanguageService {
  static const String _languageKey = 'selected_language';

  final SharedPreferencesAsync _preferences = SharedPreferencesAsync();

  // Supported languages
  static const List<String> supportedLanguages = ['en', 'hi'];

  // Save selected language
  Future<void> saveLanguage(String languageCode) async {
    if (!supportedLanguages.contains(languageCode)) {
      throw ArgumentError('Unsupported language');
    }

    await _preferences.setString(_languageKey, languageCode);
  }

  // Retrieve saved language
  Future<String?> getLanguage() async {
    final languageCode = await _preferences.getString(_languageKey);

    if (!supportedLanguages.contains(languageCode)) {
      return null;
    }

    return languageCode;
  }

  // Clear language preference
  Future<void> clearLanguage() async {
    await _preferences.remove(_languageKey);
  }
}
