import 'package:drift/drift.dart';

class LocalPatients extends Table {
  TextColumn get id => text()();
  TextColumn get clinicId => text()();
  TextColumn get fullName => text()();
  IntColumn get age => integer()();
  TextColumn get symptoms => text()();
  IntColumn get baseVersion => integer().withDefault(const Constant(0))();
  BoolColumn get dirty => boolean().withDefault(const Constant(true))();

  @override
  Set<Column> get primaryKey => {id};
}

class SyncConflictsLocal extends Table {
  TextColumn get conflictId => text()();
  TextColumn get entityId => text()();
  IntColumn get serverVersion => integer()();
  IntColumn get clientBaseVersion => integer()();

  @override
  Set<Column> get primaryKey => {conflictId};
}
