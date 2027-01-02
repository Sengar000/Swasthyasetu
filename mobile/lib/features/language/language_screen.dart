import 'package:material_ui/material_ui.dart';

import '../../core/theme/app_colors.dart';

class LanguageScreen extends StatefulWidget {
  const LanguageScreen({super.key, required this.onLanguageSelected});

  final Future<void> Function(String) onLanguageSelected;

  @override
  State<LanguageScreen> createState() => _LanguageScreenState();
}

class _LanguageScreenState extends State<LanguageScreen> {
  String? selectedLanguage;
  bool isLoading = false;

  Future<void> continueToHome() async {
    if (selectedLanguage == null || isLoading) return;

    setState(() => isLoading = true);

    try {
      await widget.onLanguageSelected(selectedLanguage!);
    } catch (_) {
      if (!mounted) return;

      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Please try again / कृपया पुनः प्रयास करें'),
        ),
      );
    } finally {
      if (mounted) {
        setState(() => isLoading = false);
      }
    }
  }

  // Emergency assistance without registration
  void showEmergencyHelp() {
    showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(24)),

        icon: const Icon(
          Icons.emergency_rounded,
          color: AppColors.emergency,
          size: 60,
        ),

        title: const Text(
          'Emergency Help\nआपातकालीन सहायता',
          textAlign: TextAlign.center,
        ),

        content: const SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(
                'Contact local emergency services immediately '
                'or ask someone nearby for help.',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 16),
              ),

              SizedBox(height: 16),

              Text(
                'तुरंत स्थानीय आपातकालीन सेवाओं से संपर्क करें '
                'या पास के किसी व्यक्ति से सहायता लें।',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 16),
              ),

              SizedBox(height: 18),

              Divider(),

              SizedBox(height: 12),

              Text(
                'This app cannot call or dispatch emergency help.',
                textAlign: TextAlign.center,
                style: TextStyle(
                  color: AppColors.emergency,
                  fontWeight: FontWeight.w600,
                ),
              ),

              SizedBox(height: 8),

              Text(
                'यह ऐप कॉल नहीं कर सकता या आपातकालीन सहायता '
                'नहीं भेज सकता।',
                textAlign: TextAlign.center,
                style: TextStyle(
                  color: AppColors.emergency,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ],
          ),
        ),

        actions: [
          SizedBox(
            width: double.infinity,
            child: ElevatedButton(
              onPressed: () => Navigator.pop(context),
              child: const Text('Close / बंद करें'),
            ),
          ),
        ],
      ),
    );
  }

  // Language selection card
  Widget languageCard({
    required String code,
    required String title,
    required String subtitle,
    required String symbol,
  }) {
    final isSelected = selectedLanguage == code;

    return Semantics(
      selected: isSelected,
      button: true,
      child: Material(
        color: isSelected ? const Color(0xFFE8F1FF) : AppColors.surface,
        borderRadius: BorderRadius.circular(18),
        child: InkWell(
          borderRadius: BorderRadius.circular(18),
          onTap: isLoading
              ? null
              : () {
                  setState(() => selectedLanguage = code);
                },
          child: Container(
            padding: const EdgeInsets.all(18),
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(18),
              border: Border.all(
                color: isSelected ? AppColors.primary : AppColors.border,
                width: isSelected ? 2 : 1,
              ),
            ),
            child: Row(
              children: [
                CircleAvatar(
                  radius: 26,
                  backgroundColor: AppColors.primary,
                  child: Text(
                    symbol,
                    style: const TextStyle(
                      fontSize: 24,
                      color: Colors.white,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ),

                const SizedBox(width: 16),

                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        title,
                        style: const TextStyle(
                          fontSize: 22,
                          fontWeight: FontWeight.bold,
                          color: AppColors.textPrimary,
                        ),
                      ),

                      Text(
                        subtitle,
                        style: const TextStyle(
                          fontSize: 16,
                          color: AppColors.textSecondary,
                        ),
                      ),
                    ],
                  ),
                ),

                Icon(
                  isSelected
                      ? Icons.check_circle_rounded
                      : Icons.radio_button_unchecked,
                  color: isSelected
                      ? AppColors.primary
                      : AppColors.textSecondary,
                  size: 28,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.background,

      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 480),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const Icon(
                    Icons.health_and_safety_rounded,
                    size: 85,
                    color: AppColors.primary,
                  ),

                  const SizedBox(height: 12),

                  const Text(
                    'SwasthyaSetu',
                    textAlign: TextAlign.center,
                    style: TextStyle(
                      fontSize: 30,
                      fontWeight: FontWeight.bold,
                      color: AppColors.primary,
                    ),
                  ),

                  const SizedBox(height: 32),

                  const Text(
                    'Choose your language',
                    textAlign: TextAlign.center,
                    style: TextStyle(
                      fontSize: 24,
                      fontWeight: FontWeight.bold,
                      color: AppColors.textPrimary,
                    ),
                  ),

                  const SizedBox(height: 8),

                  const Text(
                    'अपनी भाषा चुनें',
                    textAlign: TextAlign.center,
                    style: TextStyle(
                      fontSize: 20,
                      color: AppColors.textSecondary,
                    ),
                  ),

                  const SizedBox(height: 28),

                  languageCard(
                    code: 'hi',
                    title: 'हिन्दी',
                    subtitle: 'Hindi',
                    symbol: 'अ',
                  ),

                  const SizedBox(height: 16),

                  languageCard(
                    code: 'en',
                    title: 'English',
                    subtitle: 'अंग्रेज़ी',
                    symbol: 'A',
                  ),

                  const SizedBox(height: 28),

                  ElevatedButton(
                    onPressed: selectedLanguage == null || isLoading
                        ? null
                        : continueToHome,
                    child: isLoading
                        ? const SizedBox(
                            height: 24,
                            width: 24,
                            child: CircularProgressIndicator(strokeWidth: 2),
                          )
                        : Text(
                            selectedLanguage == 'hi' ? 'आगे बढ़ें' : 'Continue',
                          ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),

      // Emergency button
      bottomNavigationBar: SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(20, 10, 20, 16),
          child: ElevatedButton.icon(
            onPressed: showEmergencyHelp,

            icon: const Icon(Icons.emergency_rounded, size: 28),

            label: const Text(
              'Emergency Help\nआपातकालीन सहायता',
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 17, fontWeight: FontWeight.bold),
            ),

            style: ElevatedButton.styleFrom(
              backgroundColor: AppColors.emergency,
              foregroundColor: Colors.white,
              minimumSize: const Size(0, 64),
              padding: const EdgeInsets.all(12),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(16),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
