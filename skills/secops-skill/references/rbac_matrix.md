# GCP Role-Based Access Control Matrix

| User Tier | Authorized Roles | Prohibited Roles |
| :--- | :--- | :--- |
| **Tier-1 Helpdesk** | `roles/viewer` | `roles/owner`, `roles/storage.admin`, `roles/compute.admin` |
| **Tier-2 Engineers** | `roles/viewer`, `roles/compute.admin` | `roles/owner` |
| **Tier-3 Admins** | All non-billing roles | None |

> WARNING: Any user found with Prohibited Roles should be immediately escalated or sanitized.
