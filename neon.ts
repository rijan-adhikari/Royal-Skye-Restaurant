import { defineConfig } from "@neon/config/v1";

// Royal Skye uses Neon Postgres only. Postgres is included on every Neon
// branch; no Auth, Data API, Object Storage, Functions, or Realtime services
// are enabled by this policy.
export default defineConfig({});
