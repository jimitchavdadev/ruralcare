# Database and Data Model — RuralCare: Rural Healthcare Network (H07)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## 1. Database Technology
- Infrastructure images: postgres:16-alpine, redis:7-alpine

## 2. Detected Entities / Tables
- `clinics`
- `patients`
- `referrals`
- `medicine_stock`
- `sync_conflicts`

## 3. Entity Relationship Diagram
```mermaid
erDiagram
    clinics {
        int id PK
    }
    patients {
        int id PK
    }
    referrals {
        int id PK
    }
    medicine_stock {
        int id PK
    }
    sync_conflicts {
        int id PK
    }
```

## 4. Migrations & Seed Data
- Schema creation and seed data are executed during service startup or via project migration commands documented in `DEVELOPMENT_AND_SETUP.md`.
