import '../registration/registration_screen.dart';

import 'package:material_ui/material_ui.dart';

import '../../core/theme/app_colors.dart';
import '../../core/widgets/home_action_card.dart';

class HomeScreen extends StatelessWidget {
  final String languageCode;
  final VoidCallback onChangeLanguage;

  const HomeScreen({
    super.key,
    required this.languageCode,
    required this.onChangeLanguage,
  });

  bool get isHindi => languageCode == 'hi';

  // Temporary dialog for upcoming features
  void showComingSoon(BuildContext context, String title) {
    showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        icon: const Icon(
          Icons.info_outline_rounded,
          color: AppColors.primary,
          size: 45,
        ),
        title: Text(title),
        content: Text(
          isHindi
              ? 'यह सुविधा अभी उपलब्ध नहीं है।'
              : 'This feature is not available yet.',
          textAlign: TextAlign.center,
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: Text(isHindi ? 'ठीक है' : 'OK'),
          ),
        ],
      ),
    );
  }

  // Emergency assistance
  void showEmergencyHelp(BuildContext context) {
    showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        icon: const Icon(
          Icons.emergency_rounded,
          color: AppColors.emergency,
          size: 50,
        ),
        title: Text(isHindi ? 'आपातकालीन सहायता' : 'Emergency Assistance'),
        content: SingleChildScrollView(
          child: Text(
            isHindi
                ? 'तुरंत स्थानीय आपातकालीन सेवाओं से संपर्क करें या पास के किसी व्यक्ति से सहायता लें।\n\nयह ऐप सीधे सहायता नहीं भेज सकता।'
                : 'Contact local emergency services immediately or ask someone nearby for help.\n\nThis app cannot dispatch emergency assistance.',
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: Text(isHindi ? 'बंद करें' : 'Close'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.background,

      // App Bar
      appBar: AppBar(
        centerTitle: false,
        toolbarHeight: 72,
        title: const Row(
          children: [
            Icon(
              Icons.health_and_safety_rounded,
              color: AppColors.primary,
              size: 34,
            ),
            SizedBox(width: 8),
            Expanded(
              child: FittedBox(
                fit: BoxFit.scaleDown,
                alignment: Alignment.centerLeft,
                child: Text(
                  'SwasthyaSetu',
                  style: TextStyle(
                    fontSize: 22,
                    fontWeight: FontWeight.bold,
                    color: AppColors.primary,
                  ),
                ),
              ),
            ),
          ],
        ),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 12),
            child: IconButton(
              onPressed: onChangeLanguage,
              tooltip: isHindi ? 'भाषा बदलें' : 'Change Language',
              icon: const Icon(
                Icons.translate_rounded,
                color: AppColors.primary,
                size: 28,
              ),
            ),
          ),
        ],
      ),

      // Main Content
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 600),
            child: ListView(
              padding: const EdgeInsets.all(20),
              children: [
                // Welcome Banner
                Container(
                  padding: const EdgeInsets.all(24),
                  decoration: BoxDecoration(
                    gradient: const LinearGradient(
                      colors: [AppColors.primary, AppColors.secondary],
                      begin: Alignment.topLeft,
                      end: Alignment.bottomRight,
                    ),
                    borderRadius: BorderRadius.circular(24),
                  ),
                  child: Row(
                    children: [
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              isHindi ? 'नमस्ते!' : 'Namaste!',
                              style: const TextStyle(
                                fontSize: 28,
                                fontWeight: FontWeight.bold,
                                color: Colors.white,
                              ),
                            ),

                            const SizedBox(height: 8),

                            Text(
                              isHindi
                                  ? 'हम आपकी क्या मदद कर सकते हैं?'
                                  : 'How can we help you today?',
                              style: const TextStyle(
                                fontSize: 17,
                                color: Colors.white,
                                height: 1.4,
                              ),
                            ),
                          ],
                        ),
                      ),

                      const SizedBox(width: 12),

                      const Icon(
                        Icons.volunteer_activism_rounded,
                        size: 62,
                        color: Colors.white,
                      ),
                    ],
                  ),
                ),

                const SizedBox(height: 28),

                // Section Title
                Text(
                  isHindi ? 'स्वास्थ्य सेवाएँ' : 'Health Services',
                  style: Theme.of(context).textTheme.titleLarge,
                ),

                const SizedBox(height: 16),

                // Responsive Action Cards
                LayoutBuilder(
                  builder: (context, constraints) {
                    final textScale = MediaQuery.textScalerOf(context).scale(1);

                    final singleColumn =
                        constraints.maxWidth < 300 || textScale > 1.3;

                    final cardWidth = singleColumn
                        ? constraints.maxWidth
                        : (constraints.maxWidth - 14) / 2;

                    return Wrap(
                      spacing: 14,
                      runSpacing: 14,
                      children: [
                        // Patient Registration
                        SizedBox(
                          width: cardWidth,
                          child: HomeActionCard(
                            title: isHindi
                                ? 'मरीज़ पंजीकरण'
                                : 'Patient Registration',
                            icon: Icons.person_add_alt_1_rounded,
                            iconColor: AppColors.primary,
                            iconBackground: const Color(0xFFE3F2FD),
                            onTap: () {
                              Navigator.push(
                                context,
                                MaterialPageRoute(
                                  builder: (context) => RegistrationScreen(
                                    languageCode: languageCode,
                                  ),
                                ),
                              );
                            },
                          ),
                        ),

                        // Start Consultation
                        SizedBox(
                          width: cardWidth,
                          child: HomeActionCard(
                            title: isHindi
                                ? 'परामर्श शुरू करें'
                                : 'Start Consultation',
                            icon: Icons.medical_services_rounded,
                            iconColor: AppColors.secondary,
                            iconBackground: const Color(0xFFE0F2F1),
                            onTap: () => showComingSoon(
                              context,
                              isHindi
                                  ? 'परामर्श शुरू करें'
                                  : 'Start Consultation',
                            ),
                          ),
                        ),

                        // Existing Patient
                        SizedBox(
                          width: cardWidth,
                          child: HomeActionCard(
                            title: isHindi
                                ? 'पंजीकृत मरीज़'
                                : 'Existing Patient',
                            icon: Icons.person_search_rounded,
                            iconColor: const Color(0xFF673AB7),
                            iconBackground: const Color(0xFFEDE7F6),
                            onTap: () => showComingSoon(
                              context,
                              isHindi ? 'पंजीकृत मरीज़' : 'Existing Patient',
                            ),
                          ),
                        ),

                        // Pictorial Assistance
                        SizedBox(
                          width: cardWidth,
                          child: HomeActionCard(
                            title: isHindi
                                ? 'चित्रों से सहायता'
                                : 'Pictorial Help',
                            icon: Icons.collections_rounded,
                            iconColor: const Color(0xFF1565C0),
                            iconBackground: const Color(0xFFE1F5FE),
                            onTap: () => showComingSoon(
                              context,
                              isHindi ? 'चित्रों से सहायता' : 'Pictorial Help',
                            ),
                          ),
                        ),
                      ],
                    );
                  },
                ),

                const SizedBox(height: 20),

                // ASHA Assistance
                Card(
                  child: ListTile(
                    contentPadding: const EdgeInsets.symmetric(
                      horizontal: 18,
                      vertical: 12,
                    ),
                    leading: const CircleAvatar(
                      backgroundColor: Color(0xFFE0F2F1),
                      radius: 25,
                      child: Icon(
                        Icons.support_agent_rounded,
                        color: AppColors.secondary,
                        size: 30,
                      ),
                    ),
                    title: Text(
                      isHindi ? 'आशा कार्यकर्ता की सहायता' : 'ASHA Assistance',
                      style: const TextStyle(
                        fontWeight: FontWeight.bold,
                        fontSize: 17,
                      ),
                    ),
                    subtitle: Text(
                      isHindi
                          ? 'स्वास्थ्य सेवाओं में मदद लें'
                          : 'Get help with health services',
                    ),
                    trailing: const Icon(
                      Icons.arrow_forward_ios_rounded,
                      size: 18,
                    ),
                    onTap: () => showComingSoon(
                      context,
                      isHindi ? 'आशा कार्यकर्ता की सहायता' : 'ASHA Assistance',
                    ),
                  ),
                ),

                const SizedBox(height: 20),
              ],
            ),
          ),
        ),
      ),

      // Always-visible Emergency Button
      bottomNavigationBar: SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(20, 10, 20, 16),
          child: ElevatedButton.icon(
            onPressed: () => showEmergencyHelp(context),
            icon: const Icon(Icons.emergency_rounded, size: 28),
            label: Text(
              isHindi ? 'आपातकालीन सहायता' : 'Emergency Assistance',
              textAlign: TextAlign.center,
              style: const TextStyle(fontSize: 17, fontWeight: FontWeight.bold),
            ),
            style: ElevatedButton.styleFrom(
              backgroundColor: AppColors.emergency,
              foregroundColor: Colors.white,
              minimumSize: const Size(0, 60),
              padding: const EdgeInsets.all(14),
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
