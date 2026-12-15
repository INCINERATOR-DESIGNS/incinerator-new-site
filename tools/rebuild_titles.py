"""Rebuild CEW World / Tag Team / Trios title history from the booking record, dedupe defenses,
and tidy HOG title rows. Usage: python3 tools/rebuild_titles.py path/to/incinerator.db
Adds columns (safe if they exist): title_reigns.champion_label/won_from/won_time/won_rating/notes,
title_defenses.opponent_label/note."""
import sqlite3, sys, shutil
from datetime import date

db = sys.argv[1]
shutil.copyfile(db, db + ".bak")
c = sqlite3.connect(db); cur = c.cursor()
W = {n.strip().upper(): i for i, n in cur.execute("select id, canonical_name from wrestlers")}
def wid(n):
    assert n in W, f"wrestler not found: {n}"; return W[n]

for tbl, cols in {"title_reigns": ["champion_label TEXT", "won_from TEXT", "won_time TEXT", "won_rating TEXT", "notes TEXT"],
                  "title_defenses": ["opponent_label TEXT", "note TEXT"]}.items():
    have = {r[1] for r in cur.execute(f"pragma table_info({tbl})")}
    for col in cols:
        if col.split()[0] not in have: cur.execute(f"alter table {tbl} add column {col}")

nid = lambda t: (cur.execute(f"select coalesce(max(id),0)+1 from {t}").fetchone()[0])
def days(a, b): return (date.fromisoformat(b) - date.fromisoformat(a)).days

def reign(title, label, members, won, event, frm, time, stars, lost=None, lost_event=None, notes=None):
    rows = []
    for m in members:
        rid = nid("title_reigns")
        cur.execute("insert into title_reigns (id,championship_id,champion_id,won_date,won_event,lost_date,lost_event,days_held,status,"
                    "champion_label,won_from,won_time,won_rating,notes) values (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (rid, title, wid(m), won, event, lost, lost_event, days(won, lost) if lost else None,
                     "Ended" if lost else "Active", label, frm, time, stars, notes))
        rows.append(rid)
    return rows[0]

def defense(rid, opp, ev, d, t, stars, note=None):
    """opp: a single wrestler name, or (label, [members])"""
    if isinstance(opp, tuple): label, ms = opp; oid = wid(ms[0]) if ms else None
    else: label, oid = None, wid(opp)
    cur.execute("insert into title_defenses (id,reign_id,opponent_id,event_name,event_date,match_time,star_rating,opponent_label,note) values (?,?,?,?,?,?,?,?,?)",
                (nid("title_defenses"), rid, oid, ev, d, t, str(stars), label, note))

def wipe_title(t):
    ids = [r[0] for r in cur.execute("select id from title_reigns where championship_id=?", (t,))]
    cur.executemany("delete from title_defenses where reign_id=?", [(i,) for i in ids])
    cur.execute("delete from title_reigns where championship_id=?", (t,))

# ---------------- WORLD TITLE (1): David Finlay reign ----------------
fin = cur.execute("select id from title_reigns where championship_id=1 and champion_id=? and won_date='2027-10-02'", (wid("DAVID FINLAY"),)).fetchone()[0]
cur.execute("delete from title_defenses where reign_id=?", (fin,))
cur.execute("update title_reigns set won_event='CEW 1ST ANNIVERSARY (FUSION EP 45)', won_from='ILJA DRAGUNOV', lost_date='2028-05-28', lost_event='MAYDAY', days_held=?, status='Ended' where id=?", (days("2027-10-02", "2028-05-28"), fin))
for opp, ev, d, t, s in [("PETER TIHANYI", "FUSION EP 50", "2027-11-13", "14:52", 3.5), ("ILJA DRAGUNOV", "WINTER IS COMING", "2027-11-14", "21:33", 4.75),
                         ("MASCARA DORADA", "CONTINENTAL APEX 2", "2028-01-16", "16:04", 4), ("GABE KIDD", "GENESIS 2", "2028-02-20", "40:12", 4.5),
                         ("ORANGE CASSIDY", "FUSION EP 70", "2028-02-26", "16:34", 4)]:
    defense(fin, opp, ev, d, t, s)
cur.execute("update title_reigns set won_from='DAVID FINLAY', won_time='26:14', won_rating='5.0' where championship_id=1 and won_date='2028-05-28'")

# ---------------- TAG TEAM TITLE (5) ----------------
wipe_title(5)
DOGS1 = ["GABE KIDD", "CLARK CONNORS"]
r = reign(5, "THE DOGS", DOGS1, "2026-10-03", "NEW BEGINNING IN CHICAGO", "RASCALZ (TREY MIGUEL & DEZMOND XAVIER)", "14:37", "3.75", "2027-02-06", "CONTINENTAL APEX")
defense(r, ("RASCALZ (TREY MIGUEL & ZACHARY WENTZ)", ["TREY MIGUEL", "ZACHARY WENTZ"]), "GENESIS", "2026-11-28", "15:47", 3.75)
defense(r, ("MIKE BAILEY & PETER TIHANYI", ["MIKE BAILEY", "PETER TIHANYI"]), "FUSION EP 7", "2026-12-14", "15:22", 3.75)
r = reign(5, "RASCALZ", ["DEZMOND XAVIER", "ZACHARY WENTZ", "MYRON REED"], "2027-02-06", "CONTINENTAL APEX", "THE DOGS (GABE KIDD & CLARK CONNORS)", "13:48", "4.0", "2027-08-07", "FUSION EP 37",
          notes="On press, Rascalz (4 members: Trey, Dezmond, Wentz, Myron) announced Myron as the 3rd champion under the Freebird rule. Myron subbed for Dezmond at Fusion EP 25.")
for opp, ev, d, t, s in [(("ALEJANDRO & DRAGON BANE", ["ALEJANDRO", "DRAGON BANE"]), "FUSION EP 18", "2027-03-04", "12:33", 3.75),
                         (("SINNER & SAINTS", ["JUDAS ICARUS", "TRAVIS WILLIAMS"]), "FUSION EP 20", "2027-03-25", "16:41", 4),
                         (("LYKOS GYM", ["KID LYKOS", "KID LYKOS 1"]), "FUSION EP 25", "2027-05-22", "15:14", 4.25),
                         (("THE DOGS (GABE KIDD & DAVID FINLAY)", ["GABE KIDD", "DAVID FINLAY"]), "FUSION EP 32", "2027-07-10", "14:33", 4),
                         (("METALIK & NOISY BOY", ["METALIK", "NOISY BOY"]), "INCINERATOR", "2027-07-18", "16:08", 4)]:
    defense(r, opp, ev, d, t, s, "Myron Reed subbed for Dezmond Xavier" if ev == "FUSION EP 25" else None)
r = reign(5, "KRIEGER", ["KAITO KIYOMIYA", "LUKE JACOBS"], "2027-08-07", "FUSION EP 37", "RASCALZ (DEZMOND XAVIER & ZACHARY WENTZ)", "18:44", "4.5", "2027-11-13", "FUSION EP 50")
for opp, ev, d, t, s in [(("RASCALZ (MYRON REED & ZACHARY WENTZ)", ["MYRON REED", "ZACHARY WENTZ"]), "FUSION EP 38", "2027-08-21", "15:44", 4),
                         (("GRIZZLED YOUNG VETS (JAMES DRAKE & ZACK GIBSON)", ["JAMES DRAKE", "ZACK GIBSON"]), "FUSION EP 44", "2027-09-25", "15:18", 4),
                         (("FRAXIOM (AXIOM & NATHAN FRAZER)", ["AXIOM", "NATHAN FRAZER"]), "CEW 1ST ANNIVERSARY (FUSION EP 45)", "2027-10-02", "15:44", 4.5),
                         (("VANITY PROJECT (BRAD BAYLOR & RICKY SMOKES)", ["BRAD BAYLOR", "RICKY SMOKES"]), "FUSION EP 48", "2027-10-30", "12:53", 3.5)]:
    defense(r, opp, ev, d, t, s)
reign(5, "THE DOGS", ["ROBBIE X", "CLARK CONNORS"], "2027-11-13", "FUSION EP 50", "KRIEGER (KAITO KIYOMIYA & LUKE JACOBS)", "15:22", "4.0", "2028-01-16", "CONTINENTAL APEX 2")
r = reign(5, "FRAXIOM", ["AXIOM", "NATHAN FRAZER"], "2028-01-16", "CONTINENTAL APEX 2", "THE DOGS (ROBBIE X & CLARK CONNORS)", None, None)
for opp, ev, d, t, s, n in [(("THE DOGS (CLARK CONNORS & ROBBIE X)", ["CLARK CONNORS", "ROBBIE X"]), "FUSION EP 66", "2028-01-29", "14:22", 4, None),
                            (("BEAST PROTOCOL (JAKE DOYLE & MARK DAVIS)", ["JAKE DOYLE", "MARK DAVIS"]), "FUSION EP 73", "2028-03-18", "17:11", 4, None),
                            (("SINNER & SAINTS (JUDAS ICARUS & TRAVIS WILLIAMS)", ["JUDAS ICARUS", "TRAVIS WILLIAMS"]), "FUSION EP 74", "2028-03-25", "13:20", 3.5, "No contest: debuting FTR attacked both teams"),
                            (("SINNER & SAINTS, FTR, MOTOR CITY MACHINE GUN & YOUNG BUCKS", ["JUDAS ICARUS", "TRAVIS WILLIAMS", "CASH WHEELER", "DAX HARWOOD", "ALEX SHELLEY", "CHRIS SABIN", "NICK JACKSON", "MATT JACKSON"]),
                             "BEYOND BORDER", "2028-04-23", "22:28", 5, "Tag elimination: Sinner & Saints (Travis Williams & Judas Icarus), FTR (Cash Wheeler & Dax Harwood), Motor City Machine Gun (Alex Shelley & Chris Sabin), Young Bucks (Nick & Matt Jackson)"),
                            (("SUB CULTURE (MARK ANDREWS & MORGAN WEBSTER)", ["MARK ANDREWS", "MORGAN WEBSTER"]), "FUSION EP 83", "2028-06-03", "17:41", 4.5, None),
                            (("EL SKY TEAM (MISTICO & MASCARA DORADA)", ["MISTICO", "MASCARA DORADA"]), "INCINERATOR", "2028-06-25", "16:14", 4.25, None)]:
    defense(r, opp, ev, d, t, s, n)

# ---------------- WORLD TRIOS TITLE (6) ----------------
wipe_title(6)
r = reign(6, "RASCALZ", ["MYRON REED", "ZACHARY WENTZ", "DEZMOND XAVIER"], "2027-09-26", "BEYOND DESTINY",
          "TRIOS ROULETTE: SINNER & SAINTS & LIAM SLATER, KRIEGER, MARCUS & SUB CULTURE, THE DOGS, DON CALLIS FAMILY", "34:12", "5.0", "2028-02-05", "FUSION EP 67")
for opp, ev, d, t, s in [(("DON CALLIS FAMILY (SOBERANO JR & MARK DAVIS & JAKE DOYLE)", ["SOBERANO JR", "MARK DAVIS", "JAKE DOYLE"]), "CEW 1ST ANNIVERSARY (FUSION EP 45)", "2027-10-02", "14:11", 4),
                         (("VANITY PROJECT (JACKSON DRAKE & BRAD BAYLOR & RICKY SMOKES)", ["JACKSON DRAKE", "BRAD BAYLOR", "RICKY SMOKES"]), "WINTER IS COMING", "2027-11-14", "13:47", 3.5),
                         (("ALAN ANGELS & LYKOS GYM (KID LYKOS & KID LYKOS 1)", ["ALAN ANGELS", "KID LYKOS", "KID LYKOS 1"]), "FUSION EP 64", "2028-01-15", "13:27", 3.5)]:
    defense(r, opp, ev, d, t, s)
r = reign(6, "KRIEGER", ["ILJA DRAGUNOV", "PETER TIHANYI", "ZOZAYA"], "2028-02-05", "FUSION EP 67", "RASCALZ (MYRON REED & DEZMOND XAVIER & ZACHARY WENTZ)", "13:17", "4.5")
for opp, ev, d, t, s in [(("RASCALZ (MYRON REED & DEZMOND XAVIER & ZACHARY WENTZ)", ["MYRON REED", "DEZMOND XAVIER", "ZACHARY WENTZ"]), "GENESIS 2", "2028-02-20", "16:22", 4),
                         (("DON CALLIS FAMILY (JOSH ALEXANDER & KYLE FLETCHER & KAZCHIKA OKADA)", ["JOSH ALEXANDER", "KYLE FLETCHER"]), "FUSION EP 75", "2028-04-01", "19:15", 4.5),
                         (("CHARLES MASON & GRIZZLED YOUNG VETS (JAMES DRAKE & ZACK GIBSON)", ["CHARLES MASON", "JAMES DRAKE", "ZACK GIBSON"]), "FUSION EP 79", "2028-05-06", "16:08", 4.25),
                         (("LIAM SLATER & SINNER & SAINTS (JUDAS ICARUS & TRAVIS WILLIAMS)", ["LIAM SLATER", "JUDAS ICARUS", "TRAVIS WILLIAMS"]), "INCINERATOR", "2028-06-25", "14:10", 3.75)]:
    defense(r, opp, ev, d, t, s)

# ---------------- HOG cleanup ----------------
# same-day duplicate reign rows (won and "lost" the same day by the same wrestler while an active row exists)
for rid, t, ch, won in cur.execute("select id,championship_id,champion_id,won_date from title_reigns where championship_id in (9,14,15,16,17) and lost_date=won_date").fetchall():
    twin = cur.execute("select id from title_reigns where championship_id=? and champion_id=? and won_date=? and id<>? and lost_date is null", (t, ch, won, rid)).fetchone()
    if twin:
        cur.execute("update title_defenses set reign_id=? where reign_id=?", (twin[0], rid)); cur.execute("delete from title_reigns where id=?", (rid,))
# HOG tag title: opponents of the same defense (same event/date/time) become one team defense
rows = cur.execute("select d.id,d.reign_id,d.opponent_id,d.event_name,d.event_date,d.match_time,d.star_rating from title_defenses d join title_reigns r on r.id=d.reign_id where r.championship_id=14 and d.opponent_label is null order by d.id").fetchall()
inv = {i: n for n, i in W.items()}; seen = {}
for did, rid, oid, ev, d, t, s in rows:
    key = (rid, ev, d, t, s); seen.setdefault(key, []); 
    if oid not in [x[1] for x in seen[key]]: seen[key].append((did, oid))
    else: cur.execute("delete from title_defenses where id=?", (did,))
for key, lst in seen.items():
    if len(lst) > 1:
        cur.execute("update title_defenses set opponent_label=? where id=?", (" & ".join(inv[o] for _, o in lst), lst[0][0]))
        for did, _ in lst[1:]: cur.execute("delete from title_defenses where id=?", (did,))

# ---------------- global: remove exact duplicate defense rows ----------------
cur.execute("""delete from title_defenses where id not in (select min(id) from title_defenses
  group by reign_id, coalesce(opponent_id,-1), coalesce(opponent_label,''), event_name, event_date, match_time, star_rating)""")
c.commit()
print("reigns", cur.execute("select count(*) from title_reigns").fetchone()[0], "defenses", cur.execute("select count(*) from title_defenses").fetchone()[0])
c.close()
