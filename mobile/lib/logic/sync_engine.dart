import 'dart:convert';
import 'package:http/http.dart' as http;

class SyncSummary {
  final int syncedCount;
  final int conflictCount;
  SyncSummary({required this.syncedCount, required this.conflictCount});
}

class SyncEngine {
  final String apiBaseUrl;
  final http.Client client;

  SyncEngine({required this.apiBaseUrl, http.Client? client}) : client = client ?? http.Client();

  Future<SyncSummary> pushPatients(List<Map<String, dynamic>> dirtyPatients) async {
    final res = await client.post(
      Uri.parse('$apiBaseUrl/sync/push'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'patients': dirtyPatients}),
    );
    if (res.statusCode != 200) {
      throw Exception('Sync push failed (${res.statusCode})');
    }
    final data = jsonDecode(res.body) as Map<String, dynamic>;
    final synced = (data['synced'] as List).length;
    final conflicts = (data['conflicts'] as List).length;
    return SyncSummary(syncedCount: synced, conflictCount: conflicts);
  }
}
