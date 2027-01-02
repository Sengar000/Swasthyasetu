# SwasthyaSetu — Patient Mobile Application

SwasthyaSetu is a Flutter-based patient application designed to improve
access to healthcare services for rural communities.

The application prioritizes accessibility, multilingual interaction,
simple navigation and assisted patient registration.

## Project Information

| Property | Details |
|----------|---------|
| Project | SwasthyaSetu |
| Team | Byte-2-Beds |
| Module | Patient Mobile Application |
| Framework | Flutter |
| Language | Dart |
| Platform | Android |
| Development Phase | Phase 1 |
| Branch | feature/flutter-app |
| API Mode | Mock API |

## Phase 1 Features

### Application Foundation

- Feature-oriented folder structure
- Material 3 design
- Centralized application theme
- Reusable UI components
- Responsive layouts
- Lightweight state management

### Language Support

- English
- Hindi
- Local language preference persistence
- Language switching
- Automatic startup navigation

### Home Dashboard

- Patient Registration
- Start Consultation
- Existing Patient Access
- Pictorial Assistance
- ASHA Assistance
- Emergency Assistance
- Language Selection

Consultation, existing patient access, pictorial assistance and ASHA
assistance are placeholders for future development.

### Patient Registration

- Full name
- Optional phone number
- Optional village
- Date of birth
- Estimated age
- Age units
- Optional guardian details
- Assisted registration
- Demo patient consent
- Input validation
- Registration confirmation
- Mock registration response

### Emergency Assistance

Emergency guidance is available before language selection
and from the home dashboard.

The application does not require registration or authentication
to display emergency guidance.

The current demonstration does not place emergency calls,
dispatch assistance or contact emergency services.

## Technology Stack

| Technology | Purpose |
|------------|---------|
| Flutter | Application development |
| Dart | Programming language |
| Material UI | Interface components |
| Shared Preferences | Language preference storage |
| Flutter Localizations | Localization support |
| Flutter Test | Automated testing |
| JSON Fixtures | Synthetic API responses |

## Project Structure

```text
mobile/
├── android/
├── assets/
│   ├── icons/
│   ├── images/
│   ├── translations/
│   └── mock/
│       └── registration.json
├── lib/
│   ├── app/
│   │   └── app.dart
│   ├── core/
│   │   ├── config/
│   │   ├── constants/
│   │   ├── localization/
│   │   ├── network/
│   │   ├── theme/
│   │   ├── utils/
│   │   └── widgets/
│   ├── data/
│   │   ├── mock/
│   │   ├── models/
│   │   ├── repositories/
│   │   └── services/
│   ├── features/
│   │   ├── splash/
│   │   ├── language/
│   │   ├── home/
│   │   └── registration/
│   ├── shared/
│   └── main.dart
├── test/
│   ├── widget_test.dart
│   ├── validators_test.dart
│   ├── patient_repository_test.dart
│   └── responsive_test.dart
├── pubspec.yaml
└── README.md
```

Some directories are reserved for future development and may
be absent from Git checkouts until they contain files.

## Development Environment

The application was developed using the following environment.

- Flutter 3.50.4
- Dart 3.14.4
- Android Studio
- Android SDK
- Android Emulator
- Visual Studio Code
- Git

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/Sengar000/Swasthyasetu.git
cd Swasthyasetu
```

### 2. Select the Flutter development branch

After the branch has been published:

```bash
git checkout feature/flutter-app
```

### 3. Navigate to the mobile application

```bash
cd mobile
```

### 4. Verify Flutter installation

```bash
flutter doctor
```

### 5. Install dependencies

```bash
flutter pub get
```

### 6. Check available devices

```bash
flutter devices
```

### 7. Run the application

```bash
flutter run
```

## Application Flow

```text
Splash Screen
      |
Check Saved Language
      |
      +-- First Launch
      |       |
      |  Language Selection
      |
      +-- Returning User
              |
         Home Screen
              |
      Patient Registration
              |
        Form Validation
              |
      Consent Confirmation
              |
       Mock Repository
              |
      Registration Preview
              |
         Home Screen
```

Emergency guidance is accessible from the language selection
and home screens.

## Application Architecture

The application follows a feature-oriented architecture with
separate UI, model, repository and service responsibilities.

### Presentation Layer

Contains application screens and reusable widgets.

### Data Layer

Contains request models, response models, repository interfaces
and mock implementations.

### Core Layer

Contains application configuration, validation, colours,
typography and common components.

### State Management

Phase 1 uses Flutter StatefulWidget and setState for
lightweight application state management.

### Localization

English and Hindi interface labels are supported.

The selected language is stored locally using Shared Preferences.

Further centralization of translated strings is planned.

## Mock API Integration

Phase 1 uses synthetic JSON fixtures to demonstrate patient
registration without requiring a running backend.

### Shared Fixture Source

```text
backend/docs/api/fixtures/phase-2.json
```

### Registration Contract

```text
P2-08
POST /api/v1/patients/
```

### Bundled Fixture

```text
mobile/assets/mock/registration.json
```

### Mock Patient Number

```text
TEST-01-0001
```

The patient number and identifiers are synthetic examples.

Mock registration does not create a database record or
allocate a real patient number.

### Repository Structure

```text
PatientRepository
       |
MockPatientRepository
       |
Synthetic JSON Fixture
       |
RegistrationResponse
```

## Future Backend Integration

API configuration is located in:

```text
lib/core/config/api_config.dart
```

Future backend integration will require:

- A real PatientRepository implementation
- Approved API base URL configuration
- Django session authentication
- Secure cookie management
- CSRF token acquisition and rotation
- Authorized facility and staff scope
- Request timeout handling
- Registration idempotency
- Shared API error handling
- Session expiry handling
- Secure logout and local state clearing

The current application uses mock services only.

The shared API documentation must be reviewed before
connecting real backend services.

## Privacy and Security

- Use fictional patient information only.
- Do not enter real patient information during demonstrations.
- Patient registration data is not persisted by the mock repository.
- Shared Preferences is used for language preferences.
- Raw voice recordings are not collected.
- No authentication credentials are required for the demonstration.
- No real emergency dispatch is performed.
- No clinical diagnosis is provided.

## Automated Testing

### Run static analysis

```bash
flutter analyze
```

### Run all tests

```bash
flutter test
```

### Run validation tests

```bash
flutter test test/validators_test.dart
```

### Run patient model and repository tests

```bash
flutter test test/patient_repository_test.dart
```

### Run widget tests

```bash
flutter test test/widget_test.dart
```

### Run responsive layout tests

```bash
flutter test test/responsive_test.dart
```

### Phase 1 Test Coverage

| Test Category | Test Count |
|---------------|-----------:|
| Form Validation | 24 |
| Patient Model | 10 |
| Mock API | 7 |
| Widget and Navigation | 15 |
| Responsive Layout | 10 |
| Total | 66 |

Responsive tests include initial rendering on small screens
and increased text scaling.

Physical-device testing and comprehensive accessibility
testing remain recommended.

## Manual Testing Checklist

- Splash screen displays correctly
- English language selection
- Hindi language selection
- Language persistence after restart
- Home dashboard navigation
- Patient registration
- Optional phone number
- Date of birth selection
- Estimated age selection
- Consent validation
- Emergency guidance
- Mock registration confirmation
- Return to home screen

## Build Debug APK

Run the following command from the mobile directory.

```bash
flutter build apk --debug
```

The generated APK is located at:

```text
build/app/outputs/flutter-apk/app-debug.apk
```

This APK is intended for development and demonstration.

## Phase 1 Limitations

- No production backend connection
- No real patient database integration
- No production authentication
- No clinical diagnosis
- No voice recording or AI triage
- No emergency dispatch
- No offline synchronization
- No real patient number allocation
- Mock registration uses fixed synthetic identifiers

## Future Development

Future phases may include the following features according
to the approved project roadmap.

- Authenticated backend integration
- Patient profile management
- Voice-assisted symptom collection
- AI-assisted triage
- Pictorial communication
- ASHA-assisted workflows
- Referral management
- OPD queue integration
- Secure offline synchronization

## Contribution Guidelines

- Follow the repository AGENTS.md instructions.
- Flutter development is restricted to the mobile directory.
- Follow shared API contracts.
- Use synthetic data during development.
- Submit changes for team review.
- Merge approved changes into dev.
- Never merge directly into main.

## Team

**Byte-2-Beds**

SwasthyaSetu — Rural Healthcare Patient Application

Phase 1 — Flutter Application Foundation