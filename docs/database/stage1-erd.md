# Stage 1 ERD (documentary — implement in Stage 1)

Draft entities for identity and seller onboarding. UUID primary keys. UTC timestamps.

```mermaid
erDiagram
  users ||--o{ user_roles : has
  roles ||--o{ user_roles : grants
  users ||--o{ addresses : has
  users ||--o| seller_profiles : may_have
  seller_profiles ||--o{ seller_applications : submits
  seller_applications ||--o{ seller_documents : attaches
  seller_profiles ||--o| stores : owns
  seller_profiles ||--o{ seller_payment_accounts : registers
  users ||--o{ sessions : authenticates
  users ||--o{ otp_challenges : verifies

  users {
    char id PK
    string email UK
    string mobile UK
    string password_hash
    string status
    datetime created_at
  }

  roles {
    char id PK
    string code UK
  }

  user_roles {
    char user_id FK
    char role_id FK
  }

  addresses {
    char id PK
    char user_id FK
    string division
    string district
    string upazila
    string area
    string line
  }

  seller_profiles {
    char id PK
    char user_id FK
    string seller_type
    string status
  }

  seller_applications {
    char id PK
    char seller_profile_id FK
    string status
  }

  seller_documents {
    char id PK
    char application_id FK
    string storage_key
    string doc_type
  }

  stores {
    char id PK
    char seller_profile_id FK
    string name
    string slug UK
    string status
  }

  seller_payment_accounts {
    char id PK
    char seller_profile_id FK
    string provider
    string status
    text credentials_encrypted
  }

  sessions {
    char id PK
    char user_id FK
    datetime expires_at
  }

  otp_challenges {
    char id PK
    char user_id FK
    string channel
    string purpose
    datetime expires_at
  }
```

Implemented in Alembic revision `20260330_0001` (`backend/alembic/versions/20260330_0001_stage1_identity.py`).
