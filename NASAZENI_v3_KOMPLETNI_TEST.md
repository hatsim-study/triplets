# Nasazení: travní plány v3 + kompletní test (27. 11. 2026)

## Co je ve webu (GitHub Pages, tento commit)
- `docs/plans_grass.json`: plány v2 (GR*/GP*, sada klipů v2) **a** v3 (G3R*/G3P*, sada klipů v3, 52 klipů); cvičení = v3.
  Dokud běží starý Apps Script, rozdává dál plány v2 – web je zná, nic se nerozbije.
- `docs/plans_grass_complete.json` (G3C1–5, 18 částí po 28–40 trialech) a `docs/plans_complete.json` (MC1–5, 27 částí po
  60–61 trialech): kompletní test, načítá se jen po zaškrtnutí.
- `docs/clips_index_grass.json`: klipy v2 ∪ v3 (clips-grass).
- `app.js`: zaškrtávátko „Kompletní test“ na výběru studie – zobrazí se jen tehdy, když backend v `?action=health`
  hlásí `features: ["complete"]` (tj. až po nasazení nového Code.gs). Oprava: postup („Obojí“, kompletní test) se při
  načtení stránky už nepřepisuje prázdným stavem.

## Co je třeba udělat v Apps Script (ručně, v tomto pořadí)
1. **Zaregistrovat nové plány** (list `plans`): buď
   `python register_plans.py --url <APPS_SCRIPT_URL> --token <ADMIN_TOKEN> --index plan_index_v3_complete.json`,
   nebo v Google Sheets list `plans` → Soubor → Importovat → `plan_index_v3_complete.csv` → „Připojit k aktuálnímu listu“.
   (379 řádků: 154 × grass/main G3R/G3P, 90 × grass/complete G3C, 135 × mixed/complete MC.)
2. **Nahradit kód** `Code.gs` obsahem `apps_script/Code.gs` z tohoto repozitáře a **nasadit novou verzi**:
   Deploy → Manage deployments → (stávající nasazení) ✎ → Version: New version → Deploy. URL `/exec` zůstává stejná.
3. Ověřit: `<APPS_SCRIPT_URL>?action=health` vrací `"features":["complete"]`; `?action=status` má `complete_rounds`.

Nový Code.gs: kola GR*/GP* (v1/v2) se přestanou rozdávat a nevážou účastníka na své kolo (`RETIRED_ROUND_RE`);
kompletní test (`next_plan&complete=1`): jedno kolo = jeden dobrovolník (kdo v něm dokončí část nebo drží živou
rezervaci), části v pořadí, bez limitu 2 sezení; kdo odejde bez dokončené části, kolo neblokuje.

## Analýza
- Sezení kompletního testu poznáte podle plan_id `G3C*` / `MC*` (build_dataset: sloupec `complete_test`).
  Do hlavního sběru (většiny hlasů, rodina S, konfirmační test) je nemíchat – jeden člověk by vážil celé kolo.
- Smíšený kompletní test obsahuje i testovací trojice hlavního sběru; predikce HAT jsou zamčené (16.–17. 11.),
  hlasy z kompletního testu je třeba uvést v preregistraci jako dodatek (samostatná, explorativní data).
