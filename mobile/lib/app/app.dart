import 'package:material_ui/material_ui.dart';
import 'package:flutter_localizations/flutter_localizations.dart'
    show GlobalWidgetsLocalizations;

import '../core/theme/app_theme.dart';
import '../data/services/language_service.dart';
import '../features/splash/splash_screen.dart';
import '../features/language/language_screen.dart';
import '../features/home/home_screen.dart';

class SwasthyaSetuApp extends StatefulWidget {
  const SwasthyaSetuApp({super.key});

  @override
  State<SwasthyaSetuApp> createState() => _SwasthyaSetuAppState();
}

class _SwasthyaSetuAppState extends State<SwasthyaSetuApp> {
  final LanguageService _languageService = LanguageService();

  String? _languageCode;
  bool _isLoading = true;
  bool _showLanguageSelection = false;

  @override
  void initState() {
    super.initState();
    _loadLanguage();
  }

  // Load saved language on app startup
  Future<void> _loadLanguage() async {
    String? savedLanguage;

    try {
      savedLanguage = await _languageService.getLanguage();
    } catch (_) {
      savedLanguage = null;
    }

    if (!mounted) return;

    setState(() {
      _languageCode = savedLanguage;
      _isLoading = false;
    });
  }

  // Save and apply selected language
  Future<void> _selectLanguage(String code) async {
    await _languageService.saveLanguage(code);

    if (!mounted) return;

    setState(() {
      _languageCode = code;
      _showLanguageSelection = false;
    });
  }

  // Open language selection again
  void _changeLanguage() {
    setState(() {
      _showLanguageSelection = true;
    });
  }

  Widget _getCurrentScreen() {
    if (_isLoading) {
      return const SplashScreen();
    }

    if (_languageCode == null || _showLanguageSelection) {
      return LanguageScreen(onLanguageSelected: _selectLanguage);
    }

    return HomeScreen(
      languageCode: _languageCode!,
      onChangeLanguage: _changeLanguage,
    );
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'SwasthyaSetu',
      debugShowCheckedModeBanner: false,

      theme: AppTheme.lightTheme,

      locale: Locale(_languageCode ?? 'en', 'IN'),

      supportedLocales: const [Locale('en', 'IN'), Locale('hi', 'IN')],

      localizationsDelegates: const [
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
      ],

      home: _getCurrentScreen(),
    );
  }
}
