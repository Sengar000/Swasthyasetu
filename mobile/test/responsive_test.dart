import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:swasthyasetu_app/core/theme/app_theme.dart';
import 'package:swasthyasetu_app/features/home/home_screen.dart';
import 'package:swasthyasetu_app/features/language/language_screen.dart';
import 'package:swasthyasetu_app/features/registration/registration_screen.dart';
import 'package:swasthyasetu_app/features/splash/splash_screen.dart';

void main() {
  Future<void> testScreen(
    WidgetTester tester,
    Widget screen, {
    double textScale = 1.0,
  }) async {
    tester.view.physicalSize = const Size(320, 568);
    tester.view.devicePixelRatio = 1.0;

    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(
      MaterialApp(
        theme: AppTheme.lightTheme,
        builder: (context, child) {
          return MediaQuery(
            data: MediaQuery.of(context)
                .copyWith(textScaler: TextScaler.linear(textScale)),
            child: child!,
          );
        },
        home: screen,
      ),
    );

    await tester.pump();

    expect(tester.takeException(), isNull);
  }

  group('Small Screen Testing', () {
    testWidgets('Splash screen fits small devices', (tester) async {
      await testScreen(tester, const SplashScreen());
    });

    testWidgets('Language screen fits small devices', (tester) async {
      await testScreen(
        tester,
        LanguageScreen(onLanguageSelected: (code) async {}),
      );
    });

    testWidgets('English home fits small devices', (tester) async {
      await testScreen(
        tester,
        HomeScreen(languageCode: 'en', onChangeLanguage: () {}),
      );
    });

    testWidgets('Hindi home fits small devices', (tester) async {
      await testScreen(
        tester,
        HomeScreen(languageCode: 'hi', onChangeLanguage: () {}),
      );
    });

    testWidgets('English registration fits small devices', (tester) async {
      await testScreen(tester, const RegistrationScreen(languageCode: 'en'));
    });

    testWidgets('Hindi registration fits small devices', (tester) async {
      await testScreen(tester, const RegistrationScreen(languageCode: 'hi'));
    });
  });

  group('Accessibility Text Scaling', () {
    testWidgets('Home screen supports large text', (tester) async {
      await testScreen(
        tester,
        HomeScreen(languageCode: 'en', onChangeLanguage: () {}),
        textScale: 1.5,
      );
    });

    testWidgets('Hindi home supports large text', (tester) async {
      await testScreen(
        tester,
        HomeScreen(languageCode: 'hi', onChangeLanguage: () {}),
        textScale: 1.5,
      );
    });

    testWidgets('Language screen supports large text', (tester) async {
      await testScreen(
        tester,
        LanguageScreen(onLanguageSelected: (code) async {}),
        textScale: 1.5,
      );
    });

    testWidgets('Registration supports large text', (tester) async {
      await testScreen(
        tester,
        const RegistrationScreen(languageCode: 'en'),
        textScale: 1.5,
      );
    });
  });
}
