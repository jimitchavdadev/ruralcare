import 'package:flutter/material.dart';
import '../logic/sync_engine.dart';

class ClinicHomeScreen extends StatefulWidget {
  const ClinicHomeScreen({super.key});

  @override
  State<ClinicHomeScreen> createState() => _ClinicHomeScreenState();
}

class _ClinicHomeScreenState extends State<ClinicHomeScreen> {
  final _nameCtrl = TextEditingController();
  final _ageCtrl = TextEditingController(text: '35');
  final _symCtrl = TextEditingController();
  final List<Map<String, dynamic>> _offlineQueue = [];
  String _status = 'Offline-first Drift store ready';

  void _registerOffline() {
    if (_nameCtrl.text.trim().isEmpty) return;
    setState(() {
      _offlineQueue.add({
        'id': 'pat-${DateTime.now().millisecondsSinceEpoch}',
        'clinic_id': 'clinic-north',
        'full_name': _nameCtrl.text.trim(),
        'age': int.tryParse(_ageCtrl.text) ?? 35,
        'symptoms': _symCtrl.text.trim(),
        'base_version': 0,
      });
      _nameCtrl.clear();
      _symCtrl.clear();
      _status = 'Queued ${_offlineQueue.length} patient(s) locally';
    });
  }

  Future<void> _syncNow() async {
    final engine = SyncEngine(apiBaseUrl: 'http://10.0.2.2:8107/api');
    final summary = await engine.pushPatients(_offlineQueue);
    setState(() {
      _offlineQueue.clear();
      _status = 'Synced ${summary.syncedCount}, conflicts: ${summary.conflictCount}';
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('RuralCare Clinic Network')),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(_status, style: const TextStyle(fontWeight: FontWeight.bold)),
            const SizedBox(height: 12),
            TextField(controller: _nameCtrl, decoration: const InputDecoration(labelText: 'Patient Name')),
            TextField(controller: _ageCtrl, decoration: const InputDecoration(labelText: 'Age'), keyboardType: TextInputType.number),
            TextField(controller: _symCtrl, decoration: const InputDecoration(labelText: 'Symptoms')),
            const SizedBox(height: 12),
            ElevatedButton(onPressed: _registerOffline, child: const Text('Save Offline (Drift)')),
            const SizedBox(height: 8),
            OutlinedButton(onPressed: _offlineQueue.isEmpty ? null : _syncNow, child: const Text('Sync with District Hospital')),
          ],
        ),
      ),
    );
  }
}
