# SkillForge feature map

A user-facing map of the cockpit: what each screen is called, what is on it,
where its code lives, and how to check it still works. Use it to turn a vague
request ("the thing in the sidebar", "the approval popup", "the hash button")
into a file and a check before you edit anything.

UI labels are in Bahasa Indonesia; quote them exactly when searching
(`grep -rn "Verifikasi rantai hash" frontend/src`).

## How to use this map

1. Find the label the person used (or the closest one) in the tables below.
2. Open the file listed next to it. State and API calls for every screen live
   in `frontend/src/cockpit/store.tsx`; HTTP helpers in `frontend/src/lib/api.ts`.
3. After the change, run the **Verify** steps for that row, then the global
   checks at the end.
4. If you add, rename or move a screen, update this file in the same commit.

## App shell (always visible)

| What the user sees | Where | Code |
|---|---|---|
| Login screen (only when `AUTH_USERS` is set) | before the app | `cockpit/Login.tsx` → `AuthGate` |
| Left sidebar: logo, **UMUM** nav (Dasbor, Cockpit, Lantai Pabrik, Perawatan), **BANTUAN** (Panduan, Skill Studio, Dokumen API), user badge | desktop ≥ `lg` | `cockpit/Shell.tsx` → `Sidebar`, `UserBadge` in `Login.tsx` |
| Top nav strip with the same buttons | mobile / narrow | `Shell.tsx` → `MobileNav` |
| Header: plant name, shift, "SAP mock vN · Terhubung/Terputus", ID \| EN, mute toggle, **Muat ulang state** | top of every page | `Shell.tsx` → `Header` |
| Blue "Baru mengenal dunia pabrik?" banner (first visit, `localStorage.sf_guide_seen`) | top of main | `Shell.tsx` → `GuideBanner` |
| Round assistant face button, bottom right | floating | `Shell.tsx` → `ChatFab` → opens Chat drawer |
| Green toast top right | after actions | `Shell.tsx` → `Toast` |
| Red "Backend tidak terjangkau" banner | when API is down | `cockpit/Pages.tsx` → `CurrentPage` |

Page switching is client state (`Page = "dashboard" | "cockpit" | "floor" | "maintenance"` in `store.tsx`), not URL routes.

**Verify:** each nav button highlights and swaps the page; the mute icon flips;
"Muat ulang state" resets the demo (admin only when login is on); stopping the
backend shows the red banner.

## Pages

### Dasbor (`dashboard`)
`cockpit/Pages.tsx` → `DashboardPage`

- **Status Mesin**: machine counts by status (RUNNING / FAULT / IDLE / MAINTENANCE).
- **Jadwal produksi · Shift 1**: cards **Order hari ini**, **Downtime**, **OEE** (from `/api/metrics`, `backend/metrics.py`).

**Verify:** counts add up to 5 machines; OEE and downtime load (no "memuat…" stuck); after an approved reroute, moved orders show as rescheduled.

### Cockpit (`cockpit`) — disruption → proposals → approval
`cockpit/Pages.tsx` → `CockpitPage`

| Block | Code |
|---|---|
| Machine cards CNC-01 … CNC-05 (always left to right) | `cockpit/Panels.tsx` → `MachineStrip` |
| **Gantt · jadwal shift 1**; dashed blue bars = unapproved proposal | `cockpit/ShiftGantt.tsx` |
| **Telemetri live** ("Semua parameter normal") | `Panels.tsx` → `TelemetryPanel` |
| **Gangguan / What-if**: "What-if: CNC-02 rusak 3 jam", "Drill: gangguan susulan CNC-03 FAULT" | `Panels.tsx` → `WhatIfPanel` |
| **PLC (simulasi / OPC UA)**: scenarios, "Pulihkan normal", "Autonomi terbatas", alarm card, "Setujui & kirim ke PLC", "Jadwalkan perawatan sebelum rusak", Production copilot card | `Panels.tsx` → `PlcPanel`, `PlcAlarmCard`, `CopilotCard`; backend `plc_adapter/`, see `docs/PLC.md` |
| **Agen SkillForge**: step list of the chained agent run, "Satu persetujuan untuk penulisan ke SAP" | `cockpit/AgentRun.tsx` → `AgentRunPanel`; backend `backend/agent_run.py` |
| AI Supervisor work area: "Mode bebas · Simulasi Gangguan" → detecting → 3 scenarios (Rekomendasi, Biaya total, Penalti SLA, Net hemat) → resolved "Audit receipt"; safety alert view | `cockpit/AgentArea.tsx` → `AgentArea`; solver `solver/` |
| **Audit ledger** bar + "Verifikasi rantai hash" | `cockpit/Overlays.tsx` → `LedgerBar` |

**Verify:** click "What-if: CNC-02 rusak 3 jam" → phase goes detecting → proposing with 3 scenarios and dashed Gantt bars → approve in the approval modal → toast, Gantt solid, ledger count +1 → "Verifikasi rantai hash" reports an intact chain. Start a PLC scenario → alarm card appears with past fixes; "Setujui & kirim ke PLC" needs a maintenance-head/admin login when auth is on.

### Lantai Pabrik (`floor`)
`cockpit/Pages.tsx` → `FloorPage`, `FloorCell`, `Buffer`

"Lantai pabrik / Sel A": Masuk buffer → CNC-01…05 → Keluar buffer, hatched danger zones, per-cell status and temperature.

**Verify:** a machine faulted on the Cockpit shows FAULT here; order matches the physical line.

### Perawatan (`maintenance`)
`cockpit/MaintenancePage.tsx` → `MaintenancePage`; backend `knowledge/`, `backend/mechanic_updates.py`, `backend/telegram.py`

- **Laporan Kerusakan Baru**: machine + symptom → "Catat & analisis".
- **Playbook Terkirim**: cases in the ledger, with a hash-chain verify button.
- **Cari Riwayat & Kode**: exact alarm/part-code match + BM25 + metadata; filters for machine and language.
- Ask-the-documents box ("Pertanyaan" → "Tanya"), cited answers (`rag/`, see `docs/RAG.md`).
- Spare-parts stock ("Stok suku cadang").

**Verify:** submit a symptom of ≥ 3 chars → a case and playbook appear; searching an alarm code like `ALM-162` returns matching cases; answers carry source chips that open the source viewer.

## Overlays (no extra pages, by design)

| Name in UI | Opened from | Code |
|---|---|---|
| Approval modal (Order / Mesin / Perubahan / Biaya diff, "Hitung ulang skenario") | approving a scenario on Cockpit | `Overlays.tsx` → `ApprovalModal` |
| **Audit ledger** drawer ("Anda" marks your entries) | ledger bar | `Overlays.tsx` → `LedgerDrawer`; detail text `cockpit/ledgerDetail.ts`; backend `erp_adapter/audit_ledger.py` |
| **AI Supervisor** chat drawer (general / recalc modes, inline charts) | floating face button, "Hitung ulang skenario" | `Overlays.tsx` → `ChatDrawer`, `cockpit/ChatVisual.tsx`, `cockpit/Citations.tsx`, `cockpit/AiText.tsx`; backend `backend/chat_context.py`, `backend/chat_visual.py` |
| **Panduan SkillForge**: tabs "Halaman ini", "Coba 3 menit", "Kamus istilah" | sidebar Panduan, guide banner | `Overlays.tsx` → `GuideDrawer`, `PAGE_GUIDE`, `TERMS` |
| **Skill Studio**: tabs "Pustaka skill", "Ajarkan skill", "Tools", "Biaya & SLA" | sidebar Skill Studio, copilot card | `components/SkillStudio.tsx`, `components/SkillTeach.tsx` (5-step teach form: Pemicu, Pastikan masalah, Akar penyebab, Tugas mekanik, Aksi yang diizinkan; expert notes); backend `backend/skill_studio.py`, `skills/` |
| Document library / source viewer (upload, library, retrieval test) | RAG source chips, document views | `components/DocumentLibrary.tsx`, `components/SourceViewer.tsx` |

**Verify:** each overlay closes with ✕, Escape and a click on the scrim. In Skill Studio, a skill can only be approved after a passed test run of the same `skill.json`; a `trial` skill shows "Uji lapangan · saran saja" and never triggers a PLC action.

## Roles that change what users see

With `AUTH_USERS` set: **Kepala Maintenance** (`maintenance_head`) and **Admin** approve SAP writes, PLC writes, skills, cost changes and reverts; reset is admin only; viewers can only look and chat. With `AUTH_USERS` empty, login is off. Backend: `backend/auth.py`; tests: `tests/test_auth.py`.

## Global checks before calling a change done

```bash
python -m pytest tests/ -q                 # backend (CI runs this)
cd frontend && npx tsc --noEmit && npm run build   # frontend (CI runs this)
```

Then run the app (`./dev.sh`, or the commands in `README.md`) and walk the
**Verify** line of every screen you touched. UI rules to keep (see `DESIGN.md`):
14px minimum text, 48px minimum targets, status colours always paired with a
text label, CNC-01 → CNC-05 left to right.
