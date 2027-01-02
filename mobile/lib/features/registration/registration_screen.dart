import 'package:material_ui/material_ui.dart';
import 'package:flutter/services.dart';

import '../../core/theme/app_colors.dart';
import '../../core/utils/validators.dart';
import '../../core/widgets/custom_text_field.dart';
import '../../data/mock/mock_patient_repository.dart';
import '../../data/models/patient_model.dart';
import '../../data/models/registration_response.dart';
import '../../data/repositories/patient_repository.dart';

class RegistrationScreen extends StatefulWidget {
  const RegistrationScreen({
    super.key,
    required this.languageCode,
    this.repository = const MockPatientRepository(),
  });
  final String languageCode;
  final PatientRepository repository;
  @override
  State<RegistrationScreen> createState() => _RegistrationScreenState();
}

enum _AgeMethod { skip, dob, estimate }

class _RegistrationScreenState extends State<RegistrationScreen> {
  final form = GlobalKey<FormState>();
  final name = TextEditingController();
  final phone = TextEditingController();
  final village = TextEditingController();
  final dob = TextEditingController();
  final age = TextEditingController();
  final guardian = TextEditingController();
  final guardianPhone = TextEditingController();

  DateTime? birth;
  _AgeMethod method = _AgeMethod.skip;
  AgeUnit unit = AgeUnit.years;
  bool assisted = true, showGuardian = false, consent = false;
  bool busy = false, failed = false;

  bool get hindi => widget.languageCode.split('-').first == 'hi';
  String tr(String en, String hi) => hindi ? hi : en;

  @override
  void dispose() {
    for (final field in [
      name,
      phone,
      village,
      dob,
      age,
      guardian,
      guardianPhone,
    ]) {
      field.dispose();
    }
    super.dispose();
  }

  String? optional(TextEditingController field) {
    final value = field.text.trim();
    return value.isEmpty ? null : value;
  }

  Future<void> pickDate() async {
    final now = DateTime.now();
    final date = await showDatePicker(
      context: context,
      initialDate: birth ?? now,
      firstDate: DateTime(1),
      lastDate: now,
      helpText: tr('Date of birth', 'जन्म तिथि'),
    );
    if (!mounted || date == null) return;
    setState(() {
      birth = date;
      dob.text = MaterialLocalizations.of(context).formatMediumDate(date);
    });
  }

  PatientModel buildPatient() {
    final estimate = method == _AgeMethod.estimate;
    return PatientModel(
      // P2-08 synthetic example only. Never use this ID for a real write.
      id: '00000000-0000-4000-8000-000000000002',
      fullName: name.text.trim(),
      phone: optional(phone),
      village: optional(village),
      preferredLanguage: hindi ? 'hi-IN' : 'en-IN',
      dateOfBirth: method == _AgeMethod.dob ? birth : null,
      estimatedAge: estimate ? int.parse(age.text.trim()) : null,
      ageUnit: estimate ? unit : null,
      ageRecordedOn: estimate ? DateTime.now() : null,
      guardianName: showGuardian ? optional(guardian) : null,
      guardianPhone: showGuardian ? optional(guardianPhone) : null,
      isAssisted: assisted,
      registrationConsent: consent,
    );
  }

  Future<void> submit() async {
    if (busy) return;
    FocusScope.of(context).unfocus();
    if (!form.currentState!.validate()) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            tr('Check the highlighted fields.', 'चिह्नित जानकारी जाँचें।'),
          ),
        ),
      );
      return;
    }
    final approved = await showDialog<bool>(
      context: context,
      builder: (c) => AlertDialog(
        title: Text(
          tr('Confirm demo registration', 'डेमो पंजीकरण की पुष्टि करें'),
        ),
        content: SingleChildScrollView(
          child: Text(
            tr(
              'Use fictional details only. Continue with this practice registration?',
              'केवल काल्पनिक जानकारी भरें। क्या आप डेमो पंजीकरण जारी रखना चाहते हैं?',
            ),
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(c, false),
            child: Text(tr('Cancel', 'रद्द करें')),
          ),
          ElevatedButton(
            onPressed: () => Navigator.pop(c, true),
            child: Text(tr('Confirm', 'पुष्टि करें')),
          ),
        ],
      ),
    );
    if (!mounted || approved != true) return;
    setState(() {
      busy = true;
      failed = false;
    });
    try {
      final receipt = await widget.repository.registerPatient(buildPatient());
      if (!mounted || ModalRoute.of(context)?.isCurrent != true) return;
      final goHome = await showReceipt(receipt);
      if (mounted && goHome == true) Navigator.pop(context);
    } on Exception {
      // Keep the form intact. Only an explicit retry can repeat the preview.
      if (mounted) setState(() => failed = true);
    } on TypeError {
      // Malformed fixture fields can fail JSON casts.
      if (mounted) setState(() => failed = true);
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<bool?> showReceipt(RegistrationResponse response) {
    return showDialog<bool>(
      context: context,
      barrierDismissible: false,
      builder: (c) => AlertDialog(
        icon: const Icon(
          Icons.check_circle_rounded,
          color: AppColors.success,
          size: 56,
        ),
        title: Text(tr('Demo registration complete', 'डेमो पंजीकरण पूरा हुआ')),
        content: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(
                response.fullName,
                textAlign: TextAlign.center,
                style: Theme.of(c).textTheme.titleLarge,
              ),
              const SizedBox(height: 16),
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(
                  color: const Color(0xFFE3F2FD),
                  borderRadius: BorderRadius.circular(16),
                ),
                child: Column(
                  children: [
                    Text(tr('Demo patient number', 'डेमो मरीज़ संख्या')),
                    const SizedBox(height: 6),
                    Text(
                      response.patientNumber,
                      textAlign: TextAlign.center,
                      style: const TextStyle(
                        fontSize: 21,
                        fontWeight: FontWeight.bold,
                        color: AppColors.primary,
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 16),
              Text(
                tr(
                  'This is a sample number. No data was saved or sent to a server.',
                  'यह केवल उदाहरण है। कोई जानकारी सहेजी या सर्वर पर भेजी नहीं गई।',
                ),
              ),
            ],
          ),
        ),
        actions: [
          ElevatedButton.icon(
            onPressed: () => Navigator.pop(c, true),
            icon: const Icon(Icons.home_rounded),
            label: Text(tr('Back to home', 'होम पर जाएँ')),
          ),
        ],
      ),
    );
  }

  Widget heading(String label, IconData icon) => Padding(
    padding: const EdgeInsets.only(top: 12, bottom: 16),
    child: Row(
      children: [
        Icon(icon, color: AppColors.primary),
        const SizedBox(width: 10),
        Expanded(
          child: Text(label, style: Theme.of(context).textTheme.titleLarge),
        ),
      ],
    ),
  );

  Widget phoneField(TextEditingController controller, String label) =>
      CustomTextField(
        controller: controller,
        label: label,
        icon: Icons.phone_outlined,
        keyboardType: TextInputType.phone,
        maxLength: 16,
        validator: (v) => Validators.validatePhone(v, isHindi: hindi),
      );

  String unitLabel(AgeUnit u) => switch (u) {
    AgeUnit.days => tr('Days', 'दिन'),
    AgeUnit.weeks => tr('Weeks', 'सप्ताह'),
    AgeUnit.months => tr('Months', 'महीने'),
    AgeUnit.years => tr('Years', 'वर्ष'),
  };

  @override
  Widget build(BuildContext context) {
    final dateLabel = tr('Date of birth', 'जन्म तिथि');
    final ageLabel = tr('Estimated age', 'अनुमानित उम्र');
    return Scaffold(
      appBar: AppBar(title: Text(tr('Patient Registration', 'मरीज़ पंजीकरण'))),
      body: SafeArea(
        child: Align(
          alignment: Alignment.topCenter,
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 600),
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(20),
              child: Form(
                key: form,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Container(
                      padding: const EdgeInsets.all(20),
                      decoration: BoxDecoration(
                        gradient: const LinearGradient(
                          colors: [AppColors.primary, AppColors.secondary],
                        ),
                        borderRadius: BorderRadius.circular(20),
                      ),
                      child: Row(
                        children: [
                          const Icon(
                            Icons.person_add_alt_1_rounded,
                            color: Colors.white,
                            size: 42,
                          ),
                          const SizedBox(width: 14),
                          Expanded(
                            child: Text(
                              tr(
                                'New Patient Registration',
                                'नए मरीज़ का पंजीकरण',
                              ),
                              style: const TextStyle(
                                color: Colors.white,
                                fontSize: 21,
                                fontWeight: FontWeight.bold,
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 16),
                    Container(
                      padding: const EdgeInsets.all(14),
                      decoration: BoxDecoration(
                        color: const Color(0xFFE3F2FD),
                        borderRadius: BorderRadius.circular(14),
                      ),
                      child: Row(
                        children: [
                          const Icon(
                            Icons.info_outline,
                            color: AppColors.primary,
                          ),
                          const SizedBox(width: 10),
                          Expanded(
                            child: Text(
                              tr(
                                'Demo mode. Use fictional details only.',
                                'डेमो मोड। केवल काल्पनिक मरीज़ की जानकारी भरें।',
                              ),
                              style: const TextStyle(color: AppColors.primary),
                            ),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 12),
                    heading(
                      tr('Personal details', 'व्यक्तिगत जानकारी'),
                      Icons.person_outline,
                    ),
                    CustomTextField(
                      controller: name,
                      label: tr('Full name *', 'पूरा नाम *'),
                      icon: Icons.person_outline,
                      maxLength: 150,
                      validator: (v) =>
                          Validators.validateName(v, isHindi: hindi),
                    ),
                    phoneField(
                      phone,
                      tr('Phone (optional)', 'फ़ोन नंबर (वैकल्पिक)'),
                    ),
                    CustomTextField(
                      controller: village,
                      label: tr('Village (optional)', 'गाँव (वैकल्पिक)'),
                      icon: Icons.location_on_outlined,
                      maxLength: 120,
                      validator: (v) =>
                          Validators.validateVillage(v, isHindi: hindi),
                    ),
                    heading(
                      tr('Age information', 'उम्र की जानकारी'),
                      Icons.cake_outlined,
                    ),
                    DropdownButtonFormField<_AgeMethod>(
                      initialValue: method,
                      isExpanded: true,
                      decoration: InputDecoration(
                        labelText: tr('Age information', 'उम्र की जानकारी'),
                        prefixIcon: const Icon(Icons.calendar_month_outlined),
                      ),
                      items: [
                        DropdownMenuItem(
                          value: _AgeMethod.skip,
                          child: Text(tr('Skip for now', 'अभी छोड़ें')),
                        ),
                        DropdownMenuItem(
                          value: _AgeMethod.dob,
                          child: Text(dateLabel),
                        ),
                        DropdownMenuItem(
                          value: _AgeMethod.estimate,
                          child: Text(ageLabel),
                        ),
                      ],
                      onChanged: (v) {
                        if (v == null || v == method) return;
                        setState(() {
                          method = v;
                          birth = null;
                          dob.clear();
                          age.clear();
                        });
                      },
                    ),
                    const SizedBox(height: 18),
                    if (method == _AgeMethod.dob)
                      CustomTextField(
                        key: const ValueKey('dob'),
                        controller: dob,
                        label: dateLabel,
                        readOnly: true,
                        icon: Icons.calendar_today_outlined,
                        onTap: pickDate,
                        validator: (_) => Validators.validateDateOfBirth(
                          birth,
                          isHindi: hindi,
                        ),
                      ),
                    if (method == _AgeMethod.estimate) ...[
                      CustomTextField(
                        key: const ValueKey('estimated-age'),
                        controller: age,
                        label: ageLabel,
                        icon: Icons.timelapse_rounded,
                        keyboardType: TextInputType.number,
                        inputFormatters: [
                          FilteringTextInputFormatter.digitsOnly,
                        ],
                        validator: (v) =>
                            Validators.validateAge(v, isHindi: hindi),
                      ),
                      DropdownButtonFormField<AgeUnit>(
                        initialValue: unit,
                        isExpanded: true,
                        decoration: InputDecoration(
                          labelText: tr('Age unit', 'उम्र की इकाई'),
                        ),
                        items: [
                          for (final u in AgeUnit.values)
                            DropdownMenuItem(
                              value: u,
                              child: Text(unitLabel(u)),
                            ),
                        ],
                        onChanged: (v) {
                          if (v != null) setState(() => unit = v);
                        },
                      ),
                      const SizedBox(height: 18),
                    ],
                    heading(
                      tr('Guardian details', 'अभिभावक की जानकारी'),
                      Icons.family_restroom_rounded,
                    ),
                    Card(
                      child: SwitchListTile(
                        title: Text(
                          tr(
                            'Add guardian details',
                            'अभिभावक की जानकारी जोड़ें',
                          ),
                        ),
                        value: showGuardian,
                        onChanged: (v) => setState(() {
                          showGuardian = v;
                          if (!v) {
                            guardian.clear();
                            guardianPhone.clear();
                          }
                        }),
                      ),
                    ),
                    const SizedBox(height: 18),
                    if (showGuardian) ...[
                      CustomTextField(
                        controller: guardian,
                        label: tr('Guardian name', 'अभिभावक का नाम'),
                        icon: Icons.person_outline,
                        maxLength: 150,
                        validator: (v) =>
                            Validators.validateGuardianName(v, isHindi: hindi),
                      ),
                      phoneField(
                        guardianPhone,
                        tr('Guardian phone', 'अभिभावक का फ़ोन नंबर'),
                      ),
                    ],
                    heading(
                      tr('Registration assistance', 'पंजीकरण सहायता'),
                      Icons.support_agent_rounded,
                    ),
                    Card(
                      child: SwitchListTile(
                        title: Text(
                          tr('Assisted registration', 'सहायता से पंजीकरण'),
                        ),
                        subtitle: Text(
                          tr(
                            'With help from health staff',
                            'स्वास्थ्य कर्मचारी की सहायता से',
                          ),
                        ),
                        value: assisted,
                        onChanged: (v) => setState(() => assisted = v),
                      ),
                    ),
                    const SizedBox(height: 12),
                    heading(
                      tr('Patient consent', 'मरीज़ की सहमति'),
                      Icons.verified_user_outlined,
                    ),
                    FormField<bool>(
                      initialValue: false,
                      validator: (v) =>
                          Validators.validateConsent(v, isHindi: hindi),
                      builder: (state) => Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Card(
                            child: CheckboxListTile(
                              controlAffinity: ListTileControlAffinity.leading,
                              value: consent,
                              title: Text(
                                tr(
                                  'The fictional patient agrees to this demo registration.',
                                  'काल्पनिक मरीज़ इस डेमो पंजीकरण के लिए सहमत है।',
                                ),
                              ),
                              onChanged: (v) {
                                consent = v ?? false;
                                state.didChange(consent);
                                state.validate();
                              },
                            ),
                          ),
                          if (state.hasError)
                            Text(
                              state.errorText!,
                              style: const TextStyle(color: AppColors.error),
                            ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 24),
                    if (failed)
                      Padding(
                        padding: const EdgeInsets.only(bottom: 12),
                        child: Semantics(
                          liveRegion: true,
                          child: Text(
                            tr(
                              'Could not load the demo result. Check the mock file and try again.',
                              'डेमो परिणाम नहीं खुला। मॉक फ़ाइल जाँचकर दोबारा कोशिश करें।',
                            ),
                            style: const TextStyle(color: AppColors.error),
                          ),
                        ),
                      ),
                    ElevatedButton.icon(
                      onPressed: busy ? null : submit,
                      icon: busy
                          ? const SizedBox.square(
                              dimension: 22,
                              child: CircularProgressIndicator(strokeWidth: 2),
                            )
                          : Icon(
                              failed
                                  ? Icons.refresh
                                  : Icons.person_add_alt_1_rounded,
                            ),
                      label: Text(
                        busy
                            ? tr('Processing…', 'प्रक्रिया जारी है…')
                            : failed
                            ? tr('Retry', 'पुनः प्रयास करें')
                            : tr(
                                'Register Patient (Demo)',
                                'मरीज़ पंजीकरण (डेमो)',
                              ),
                      ),
                    ),
                    const SizedBox(height: 14),
                    OutlinedButton(
                      onPressed: busy ? null : () => Navigator.pop(context),
                      child: Text(tr('Cancel', 'रद्द करें')),
                    ),
                    const SizedBox(height: 20),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
