import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:swasthyasetu_app/features/splash/splash_screen.dart';
import 'package:swasthyasetu_app/features/language/language_screen.dart';
import 'package:swasthyasetu_app/features/home/home_screen.dart';
import 'package:swasthyasetu_app/features/registration/registration_screen.dart';

void main() {
  Widget buildTestApp(Widget screen) {
    return MaterialApp(home: screen);
  }

  group('Splash Screen Tests', () {
    testWidgets('Displays application name', (tester) async {
      await tester.pumpWidget(buildTestApp(const SplashScreen()));

      expect(find.text('SwasthyaSetu'), findsOneWidget);
    });

    testWidgets('Displays Hindi application name', (tester) async {
      await tester.pumpWidget(buildTestApp(const SplashScreen()));

      expect(find.text('स्वास्थ्य सेतु'), findsOneWidget);
    });

    testWidgets('Displays loading indicator', (tester) async {
      await tester.pumpWidget(buildTestApp(const SplashScreen()));

      expect(find.byType(CircularProgressIndicator), findsOneWidget);
    });
  });

  group('Language Selection Tests', () {
    testWidgets('Displays English and Hindi', (tester) async {
      await tester.pumpWidget(
        buildTestApp(LanguageScreen(onLanguageSelected: (code) async {})),
      );

      expect(find.text('English'), findsOneWidget);
      expect(find.text('हिन्दी'), findsOneWidget);
    });

    testWidgets('Hindi selection works', (tester) async {
      String? selectedLanguage;

      await tester.pumpWidget(
        buildTestApp(
          LanguageScreen(
            onLanguageSelected: (code) async {
              selectedLanguage = code;
            },
          ),
        ),
      );

      await tester.tap(find.text('हिन्दी'));
      await tester.pumpAndSettle();

      expect(find.text('आगे बढ़ें'), findsOneWidget);

      await tester.ensureVisible(find.text('आगे बढ़ें'));
      await tester.pumpAndSettle();

      await tester.tap(find.text('आगे बढ़ें'));
      await tester.pumpAndSettle();

      expect(selectedLanguage, 'hi');
    });

    testWidgets('English selection works', (tester) async {
      String? selectedLanguage;

      await tester.pumpWidget(
        buildTestApp(
          LanguageScreen(
            onLanguageSelected: (code) async {
              selectedLanguage = code;
            },
          ),
        ),
      );

      await tester.ensureVisible(find.text('English'));
      await tester.pumpAndSettle();

      await tester.tap(find.text('English'));
      await tester.pumpAndSettle();

      await tester.ensureVisible(find.text('Continue'));
      await tester.pumpAndSettle();

      await tester.tap(find.text('Continue'));
      await tester.pumpAndSettle();

      expect(selectedLanguage, 'en');
    });

    testWidgets('Emergency help works before registration', (tester) async {
      await tester.pumpWidget(
        buildTestApp(LanguageScreen(onLanguageSelected: (code) async {})),
      );

      await tester.tap(find.byIcon(Icons.emergency_rounded));
      await tester.pumpAndSettle();

      expect(find.byType(AlertDialog), findsOneWidget);

      expect(find.textContaining('cannot call'), findsOneWidget);
    });
  });

  group('Home Screen Tests', () {
    testWidgets('English home screen loads', (tester) async {
      await tester.pumpWidget(
        buildTestApp(HomeScreen(languageCode: 'en', onChangeLanguage: () {})),
      );

      expect(find.text('SwasthyaSetu'), findsOneWidget);
      expect(find.text('Health Services'), findsOneWidget);
      expect(find.text('Patient Registration'), findsOneWidget);
    });

    testWidgets('Hindi home screen loads', (tester) async {
      await tester.pumpWidget(
        buildTestApp(HomeScreen(languageCode: 'hi', onChangeLanguage: () {})),
      );

      expect(find.text('स्वास्थ्य सेवाएँ'), findsOneWidget);
      expect(find.text('मरीज़ पंजीकरण'), findsOneWidget);
    });

    testWidgets('Language change button works', (tester) async {
      bool languageChanged = false;

      await tester.pumpWidget(
        buildTestApp(
          HomeScreen(
            languageCode: 'en',
            onChangeLanguage: () {
              languageChanged = true;
            },
          ),
        ),
      );

      await tester.tap(find.byIcon(Icons.translate_rounded));
      await tester.pumpAndSettle();

      expect(languageChanged, isTrue);
    });

    testWidgets('Registration navigation works', (tester) async {
      await tester.pumpWidget(
        buildTestApp(HomeScreen(languageCode: 'en', onChangeLanguage: () {})),
      );

      await tester.ensureVisible(find.text('Patient Registration'));

      await tester.pumpAndSettle();

      await tester.tap(find.text('Patient Registration'));
      await tester.pumpAndSettle();

      expect(find.byType(RegistrationScreen), findsOneWidget);
    });

    testWidgets('Emergency assistance dialog opens', (tester) async {
      await tester.pumpWidget(
        buildTestApp(HomeScreen(languageCode: 'en', onChangeLanguage: () {})),
      );

      await tester.tap(find.text('Emergency Assistance'));

      await tester.pumpAndSettle();

      expect(find.byType(AlertDialog), findsOneWidget);
    });
  });

  group('Registration Screen Tests', () {
    testWidgets('Registration form loads', (tester) async {
      await tester.pumpWidget(
        buildTestApp(const RegistrationScreen(languageCode: 'en')),
      );

      expect(find.byType(Form), findsOneWidget);

      expect(find.byType(TextFormField), findsWidgets);
    });

    testWidgets('Hindi registration screen loads', (tester) async {
      await tester.pumpWidget(
        buildTestApp(const RegistrationScreen(languageCode: 'hi')),
      );

      expect(find.text('मरीज़ पंजीकरण'), findsOneWidget);
    });

    testWidgets('Consent checkbox is available', (tester) async {
      await tester.pumpWidget(
        buildTestApp(const RegistrationScreen(languageCode: 'en')),
      );

      expect(find.byType(CheckboxListTile), findsOneWidget);
    });
  });
}
