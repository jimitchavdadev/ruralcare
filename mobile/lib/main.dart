import 'package:flutter/material.dart';
import 'ui/clinic_home_screen.dart';

void main() {
  runApp(const RuralCareApp());
}

class RuralCareApp extends StatelessWidget {
  const RuralCareApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'RuralCare',
      theme: ThemeData(colorSchemeSeed: Colors.teal, useMaterial3: true),
      home: const ClinicHomeScreen(),
    );
  }
}
