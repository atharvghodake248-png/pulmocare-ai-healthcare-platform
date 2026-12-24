# Zero-Cost (₹0) Deployment Architecture — PulmoCare AI

This guide documents the **100% ₹0 / Zero-Subscription** deployment architecture for PulmoCare AI, including verified free-tier limits, credit-card requirements, persistent storage, and automated backups.

---

## 1. Platform Comparison (Verified Free-Tier Limits)

| Layer | Platform | Free-Tier Limits | Credit Card? | PyTorch + Persistent Storage Verdict |
| :--- | :--- | :--- | :--- | :--- |
| **Frontend** | **Cloudflare Pages** | Unlimited bandwidth & static requests, 500 builds/mo, free `*.pages.dev` HTTPS | **No** | **Ideal.** `frontend/public/_redirects` included for React Router SPA. |
| **Backend (Primary)** | **Oracle Cloud Always Free (ARM)** | 2 OCPUs, 12 GB RAM, up to 200 GB persistent block storage, 10 TB/mo egress | **Yes** (ID check only; ₹0 charged) | **Best.** Persistent disk for X-rays + 12 GB RAM for ConvNeXtV2 & DenseNet121. |
| **Backend (No-Card Alt)** | **Hugging Face Spaces (CPU Basic)** | 2 vCPU, 16 GB RAM, 50 GB **ephemeral** disk, sleeps after 48h idle | **No** | **Good compute, ephemeral disk.** Pair with Supabase Storage (1 GB free) for X-rays. |
| **Backend (Not Suitable)** | Render / Railway Free | Render: 512 MB RAM (OOMs on PyTorch); Railway: $5 trial then paid | Varies | **Unsuitable** for ConvNeXtV2 + DenseNet121. |
| **Database** | **Neon PostgreSQL Free** | 1 GB storage/project, 100 CU-hours/mo, autoscales to 2 CU, 5-min idle sleep | **No** | **Ideal.** Set `DATABASE_URL` & `AUTO_CREATE_TABLES=true`. |
| **AI Model Weights** | **Hugging Face Hub Free** | Unlimited public model repo storage, direct HTTPS URLs | **No** | **Ideal.** Host `best_convnextv2.pth` (319 MB) & `best_model_densenet.pth` (29 MB). |
| **Source Code** | **GitHub Free** | Unlimited public/private repos | **No** | **Ideal.** `.gitignore` blocks `.env`, `storage/`, and `.pth` files. |

### Important Limitations to Know Honestly
- **Oracle Cloud Always Free:** Requires a real debit/credit card for anti-fraud verification (never charged unless you manually upgrade to Pay-As-You-Go). ARM capacity can occasionally show `"Out of host capacity"` during peak hours, and Oracle reclaims instances if 95th-percentile CPU, network, AND memory stay below 20% for 7 consecutive days.
- **Groq API:** Free developer tier has rate/token limits and no SLA.
- **Custom Domain:** Use free provided subdomains (`*.pages.dev` + DuckDNS `*.duckdns.org` with free Let's Encrypt HTTPS via Caddy) to keep domain cost at **₹0**.

---

## 2. Step-by-Step ₹0 Deployment

### Step A: Upload AI Models to Hugging Face Hub (Free, No Card)
1. Create a free account at [huggingface.co](https://huggingface.co) and create a **Model** repository (e.g., `yourname/pulmocare-xray-models`).
2. Upload `best_convnextv2.pth` and `best_model_densenet` (zipped or saved as `.pth`).
3. Copy their direct `resolve/main/` URLs for `XRAY_MODEL_URL` and `DENSENET_MODEL_URL`.

### Step B: Create Neon PostgreSQL Database (Free, No Card)
1. Sign up at [neon.tech](https://neon.tech) and create a project (`pulmocare-db`).
2. Copy the connection string and prefix it with `postgresql+psycopg2://`:
   `postgresql+psycopg2://user:password@ep-xxxx.aws.neon.tech/neondb?sslmode=require`

### Step C: Deploy Backend on Oracle Cloud Always Free ARM VM (₹0)
1. Provision an **Ubuntu 22.04/24.04 ARM64** VM (`VM.Standard.A1.Flex`, 2 OCPUs, 12 GB RAM, 50 GB Boot Volume).
2. Open ingress ports `80` and `443` in the Oracle VCN Security List (and `ufw allow 80,443/tcp`).
3. Clone your GitHub repo and create `.env` (using `.env.example`) with:
   - `DATABASE_URL=<Neon URL>`
   - `AUTO_CREATE_TABLES=true`
   - `STORAGE_ROOT=/var/lib/pulmocare/storage` (persistent block volume!)
   - `XRAY_MODEL_URL=<HF URL>` & `DENSENET_MODEL_URL=<HF URL>`
   - `XRAY_DEVICE=cpu`
   - `GROQ_API_KEY=<Your Groq Key>`
   - `FRONTEND_URL=https://pulmocare-ai.pages.dev`
   - `BACKEND_CORS_ORIGINS=https://pulmocare-ai.pages.dev`
4. Run with Docker (`docker build -t pulmocare-api ./backend && docker run -d --restart=always -p 127.0.0.1:8000:8000 --env-file .env -v /var/lib/pulmocare/storage:/app/storage pulmocare-api`).
5. Point a free **DuckDNS** subdomain (`pulmocare-api.duckdns.org`) to the VM IP and run **Caddy** for automatic free HTTPS:
   ```caddyfile
   pulmocare-api.duckdns.org {
       reverse_proxy 127.0.0.1:8000
   }
   ```

### Step D: Deploy Frontend on Cloudflare Pages (Free, No Card)
1. Push your repo to GitHub.
2. In **Cloudflare Dashboard → Workers & Pages → Create → Pages → Connect to Git**:
   - **Root directory:** `frontend`
   - **Build command:** `npm run build`
   - **Build output directory:** `dist`
   - **Environment variable:** `VITE_API_BASE_URL=https://pulmocare-api.duckdns.org`
3. Deploy — your app will be live at `https://<project>.pages.dev` with automatic HTTPS and unlimited bandwidth.

---

## 3. Backup Strategy (₹0)
Run `python -m scripts.backup_platform` via cron on the Oracle VM to create timestamped:
- `database_backup.sql` (`pg_dump` from Neon PostgreSQL)
- `storage_files.tar.gz` (all uploaded chest X-rays, reports, prescriptions, and receipts)

You can sync `/var/lib/pulmocare/backups` to a free private GitHub/Hugging Face backup or download periodically.
