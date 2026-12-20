import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:ruralcare_mobile/logic/sync_engine.dart';

void main() {
  test('SyncEngine reports synced and conflict counts', () async {
    final mockClient = MockClient((req) async {
      return http.Response(jsonEncode({'synced': [{'id': 'p1', 'version': 1}], 'conflicts': []}), 200);
    });
    final engine = SyncEngine(apiBaseUrl: 'http://localhost:8107/api', client: mockClient);
    final summary = await engine.pushPatients([{'id': 'p1'}]);
    expect(summary.syncedCount, 1);
    expect(summary.conflictCount, 0);
  });
}
