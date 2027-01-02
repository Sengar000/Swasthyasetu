import 'package:flutter_test/flutter_test.dart';
import 'package:swasthyasetu_app/core/utils/validators.dart';

void main() {
  group('Patient Name Validation', () {
    test('Valid patient name is accepted', () {
      expect(
        Validators.validateName('Synthetic Patient A', isHindi: false),
        isNull,
      );
    });

    test('Empty name is rejected', () {
      expect(Validators.validateName('', isHindi: false), isNotNull);
    });

    test('Whitespace-only name is rejected', () {
      expect(Validators.validateName('   ', isHindi: false), isNotNull);
    });

    test('Hindi name is accepted', () {
      expect(Validators.validateName('काल्पनिक मरीज़', isHindi: true), isNull);
    });

    test('Name exceeding 150 characters is rejected', () {
      expect(Validators.validateName('A' * 151, isHindi: false), isNotNull);
    });
  });

  group('Phone Number Validation', () {
    test('Empty phone number is accepted', () {
      expect(Validators.validatePhone('', isHindi: false), isNull);
    });

    test('Null phone number is accepted', () {
      expect(Validators.validatePhone(null, isHindi: false), isNull);
    });

    test('Numeric phone input is accepted', () {
      expect(Validators.validatePhone('0000000000', isHindi: false), isNull);
    });

    test('Alphabetic phone input is rejected', () {
      expect(Validators.validatePhone('abcdef', isHindi: false), isNotNull);
    });

    test('Phone exceeding 16 characters is rejected', () {
      expect(
        Validators.validatePhone('12345678901234567', isHindi: false),
        isNotNull,
      );
    });
  });

  group('Age Validation', () {
    test('Valid age is accepted', () {
      expect(Validators.validateAge('25', isHindi: false), isNull);
    });

    test('Zero age is accepted', () {
      expect(Validators.validateAge('0', isHindi: false), isNull);
    });

    test('Negative age is rejected', () {
      expect(Validators.validateAge('-5', isHindi: false), isNotNull);
    });

    test('Alphabetic age is rejected', () {
      expect(Validators.validateAge('abc', isHindi: false), isNotNull);
    });

    test('Decimal age is rejected', () {
      expect(Validators.validateAge('12.5', isHindi: false), isNotNull);
    });
  });

  group('Date of Birth Validation', () {
    test('Past date is accepted', () {
      expect(
        Validators.validateDateOfBirth(DateTime(2000, 1, 1), isHindi: false),
        isNull,
      );
    });

    test('Future date is rejected', () {
      expect(
        Validators.validateDateOfBirth(
          DateTime.now().add(const Duration(days: 10)),
          isHindi: false,
        ),
        isNotNull,
      );
    });

    test('Missing selected DOB is rejected', () {
      expect(Validators.validateDateOfBirth(null, isHindi: false), isNotNull);
    });
  });

  group('Consent Validation', () {
    test('Accepted consent is valid', () {
      expect(Validators.validateConsent(true, isHindi: false), isNull);
    });

    test('Missing consent is rejected', () {
      expect(Validators.validateConsent(false, isHindi: false), isNotNull);
    });
  });

  group('Village and Guardian Validation', () {
    test('Empty village is accepted', () {
      expect(Validators.validateVillage('', isHindi: false), isNull);
    });

    test('Village exceeding 120 characters is rejected', () {
      expect(Validators.validateVillage('A' * 121, isHindi: false), isNotNull);
    });

    test('Empty guardian name is accepted', () {
      expect(Validators.validateGuardianName('', isHindi: false), isNull);
    });
  });

  group('Hindi Localization Validation', () {
    test('Hindi error message is displayed', () {
      expect(
        Validators.validateName('', isHindi: true),
        'कृपया पूरा नाम दर्ज करें',
      );
    });
  });
}
