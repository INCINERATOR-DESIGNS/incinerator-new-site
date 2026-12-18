from pathlib import Path
import html
import os
import re
import sqlite3

import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent

# Website browsing uses the main database. INCINERATOR_DB_PATH can override it.
DATABASE = Path(
    os.environ.get("INCINERATOR_DB_PATH", str(BASE_DIR / "incinerator.db"))
).expanduser().resolve()

LOGO_PATH = next((f for f in BASE_DIR.iterdir() if f.name.lower() == "incinerator.jpg"), BASE_DIR / "incinerator.jpg")

st.set_page_config(page_title="INCINERATOR | CEW Database", page_icon="🔥", layout="wide", initial_sidebar_state="expanded")

st.markdown(r"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@700;800&family=Inter:wght@400;600;700&display=swap');
:root{--fire:#f04444;--ink:#0b0c0f;--panel:#15171c;--line:#2b2e36;--muted:#9ca3af}

.stApp{background:radial-gradient(ellipse at 15% -15%,#341719 0%,#111216 36%,#0b0c0f 78%);color:#f5f5f5;font-family:Inter,sans-serif}
.block-container{max-width:1440px;padding-top:2rem;padding-bottom:3rem}

section[data-testid="stSidebar"]{background:#101115;border-right:1px solid #292b31;min-width:320px !important;max-width:320px !important;}
section[data-testid="stSidebar"] [data-testid="stImage"] img{background:transparent !important;border-radius:0px;margin-bottom:12px;padding:0 5px}

h1,h2,h3{font-family:'Barlow Condensed',sans-serif!important;letter-spacing:.3px}
h1{font-size:3.3rem!important;font-weight:800!important;color:#fff!important} h2{font-size:2rem!important;color:#fff!important} h3{font-size:1.35rem!important;color:#fff!important}
.eyebrow{color:#ff6868;text-transform:uppercase;letter-spacing:2.5px;font-weight:800;font-size:.72rem}

.hero{border:1px solid #49282c;background:linear-gradient(115deg,rgba(103,24,31,.56),rgba(24,25,31,.92) 54%,rgba(19,20,25,.96));border-radius:18px;padding:26px 30px;margin:6px 0 22px;position:relative;overflow:hidden}
.hero-title{font-family:'Barlow Condensed';font-size:3.2rem;font-weight:800;line-height:1.05;color:white}.hero-sub{color:#c7c7cc;font-size:.92rem;margin-top:8px;letter-spacing:.6px}

.metric{background:linear-gradient(145deg,#1b1d23,#131419);border:1px solid #30323b;border-radius:13px;padding:17px 19px;min-height:105px}.metric-label{font-size:.76rem;color:#aeb2bc;text-transform:uppercase;letter-spacing:1.2px;font-weight:700}.metric-value{font-family:'Barlow Condensed';font-size:2.55rem;line-height:1.1;color:#fff;font-weight:700;margin-top:6px}.metric-value.red{color:#ff6262}

.match-card,.profile-card{background:linear-gradient(145deg,#191b21,#111216);border:1px solid #30323b;border-radius:15px;padding:17px 19px;margin:0 0 13px}.match-meta{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;color:#a6aab4;font-size:.75rem;font-weight:700;letter-spacing:.7px;text-transform:uppercase}.match-type{display:inline-block;background:#302024;border:1px solid #6c3038;color:#ff9696;border-radius:99px;padding:3px 9px;font-size:.69rem;font-weight:800}.matchup{font-family:'Barlow Condensed';font-size:1.42rem;font-weight:700;line-height:1.25;color:#f7f7f8;margin:13px 0 10px;overflow-wrap:anywhere}.match-bottom{border-top:1px solid #2c2e35;padding-top:11px;display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;color:#c4c7ce;font-size:.82rem}.winner{color:#86efac;font-weight:800}.rating{font-weight:800}.review{color:#ffbd69;font-size:.72rem;font-weight:700}.profile-name{font-family:'Barlow Condensed';font-size:1.35rem;font-weight:700;color:#fff}.profile-sub{color:#a6aab4;font-size:.77rem;margin-top:4px}
.stButton>button{border-radius:9px;border:1px solid #4a3034;background:#21171a;color:#fff;font-weight:700}.stButton>button:hover{border-color:#f04444;color:#fff;background:#351b20}hr{border-color:#2d3038}footer{visibility:hidden}

div[data-testid="stSidebarNav"] {display: none !important;}
div[data-testid="stRadio"] {display: none !important;}

.nav-container {display: flex; flex-direction: column; gap: 8px; margin-top: 15px;}
.stButton > button[key^="nav_"] {
    background: #16171d !important;
    border: 1px solid #252730 !important;
    color: #9ca3af !important;
    border-radius: 6px !important;
    padding: 12px 14px !important;
    text-align: left !important;
    font-size: 0.85rem !important;
    font-weight: 700 !important;
    letter-spacing: 0.8px !important;
    width: 100% !important;
    transition: all 0.2s ease-in-out !important;
}
</style>
""", unsafe_allow_html=True)

def db_stamp(path: Path) -> float:
    return path.stat().st_mtime if path.exists() else 0.0

@st.cache_data(show_spinner="Connecting to the CEW archive…")
def load_tables(db_path: str, stamp: float = 0.0):
    path = Path(db_path)
    if not path.exists(): return {}
    uri = path.as_uri() + "?mode=ro"
    with sqlite3.connect(uri, uri=True) as conn:
        names = pd.read_sql_query("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name", conn)["name"].tolist()
        return {name: pd.read_sql_query(f'SELECT * FROM "{name.replace(chr(34), chr(34)*2)}"', conn) for name in names}

def table(tables, name): return tables.get(name, pd.DataFrame())
def clean(v, default=""):
    if v is None or pd.isna(v) or str(v).strip().lower() in {"", "none", "nan"}: return default
    return str(v).strip()
def esc(v): return html.escape(str(v))
def datefmt(v):
    v = clean(v)
    if not v: return "DATE NOT RECORDED"
    try: return pd.to_datetime(v).strftime("%d %b %Y").upper()
    except Exception: return v.upper()
def metric(label, value, red=False):
    st.markdown(f'<div class="metric"><div class="metric-label">{esc(label)}</div><div class="metric-value {"red" if red else ""}">{esc(value)}</div></div>', unsafe_allow_html=True)

def match_card(r):
    rating = clean(r.get("rating", ""))
    try:
        score = float(rating); rating_text = f"★ {score:g}"; color = "#f5c542" if score >= 4.75 else "#22c55e" if score >= 4 else "#3b82f6" if score >= 2.75 else "#ef4444"
    except (ValueError, TypeError): rating_text, color = "UNRATED", "#9ca3af"
    meta = f'#{esc(clean(r.get("match_number", r.get("id", "—"))))} · {esc(clean(r.get("event"), "EVENT NOT RECORDED"))} · {esc(datefmt(r.get("event_date")))}'
    details = [f'FINISH · {esc(clean(r.get("finish"), "NOT RECORDED"))}']
    if clean(r.get("match_time")): details.append(f'TIME · {esc(clean(r.get("match_time")))}')
    if clean(r.get("venue")): details.append(f'VENUE · {esc(clean(r.get("venue")))}')
    
    review = '<span class="review">⚠ NEEDS DATA REVIEW</span>' if clean(r.get("review_required"), "0") in {"1", "True", "true"} else ""
    
    # This is the magic part that fixes the history view
    matchup_text = clean(r.get("match_card", r.get("opponent_names")))
    if not matchup_text:
        matchup_text = "MATCHUP DETAILS PENDING"
        
    result_text = clean(r.get("result", r.get("wrestler_result")), "RESULT NOT RECORDED")
    
    st.markdown(f'<div class="match-card"><div class="match-meta"><span>{meta}</span><span class="match-type">{esc(clean(r.get("match_type"), "MATCH"))}</span></div><div class="matchup">{esc(matchup_text)}</div><div class="match-bottom"><span>RESULT · <span class="winner">{esc(result_text)}</span></span><span class="rating" style="color:{color}">{rating_text}</span><span>{" · ".join(details)}</span>{review}</div></div>', unsafe_allow_html=True)
try: tables = load_tables(str(DATABASE), db_stamp(DATABASE))
except Exception as e:
    st.error("The database could not be read."); st.exception(e); st.stop()
if not tables: st.error(f"No database tables found at {DATABASE}."); st.stop()
profiles, matches, history = table(tables,"wrestler_profiles"), table(tables,"matches"), table(tables,"wrestler_match_history")
teams, factions = table(tables,"teams"), table(tables,"factions")
team_members, faction_members = table(tables,"team_members"), table(tables,"faction_members")
wrestlers = table(tables,"wrestlers")
if not wrestlers.empty and "id" in wrestlers and "canonical_name" in wrestlers:
    wrestler_name_by_id = {str(r["id"]): clean(r["canonical_name"], "Unknown wrestler") for _, r in wrestlers.iterrows()}
else:
    wrestler_name_by_id = {}
_latest = pd.to_datetime(matches["event_date"], errors="coerce").max() if "event_date" in matches else pd.NaT
LATEST_DATE = _latest if pd.notna(_latest) else pd.Timestamp.today().normalize()

title_reigns_df, title_defenses_df = table(tables, "title_reigns"), table(tables, "title_defenses")

def first_text(g, col):
    if col not in g: return ""
    vals = [clean(v) for v in g[col].dropna().tolist() if clean(v)]
    return vals[0] if vals else ""

def title_groups(title_id):
    """One entry per reign. Team reigns (one DB row per wrestler) are merged by title + won date.
    A reign with no lost date ends when the next reign begins; the newest reign with no end is the current one.
    Days are always computed from dates (the stored days_held column is only used for the data-health check)."""
    if title_reigns_df.empty: return []
    rows = title_reigns_df[title_reigns_df["championship_id"].astype(str) == str(title_id)].copy()
    rows["_won"] = pd.to_datetime(rows["won_date"], errors="coerce")
    rows = rows.dropna(subset=["_won"]).sort_values(["_won", "id"])
    groups = []
    for won, g in rows.groupby("_won", sort=True):
        lost_all = pd.to_datetime(g["lost_date"], errors="coerce")
        lost = lost_all.max() if lost_all.notna().all() else pd.NaT  # ended only if EVERY row in the reign has ended
        stored = pd.to_numeric(g["days_held"], errors="coerce").dropna()
        groups.append({"won": won, "event": clean(g["won_event"].iloc[0], "Unknown event"),
                       "ids": [str(i) for i in dict.fromkeys(g["champion_id"].tolist())], "row_ids": g["id"].tolist(),
                       "lost": lost, "lost_event": clean(g["lost_event"].dropna().iloc[0]) if g["lost_event"].notna().any() else "",
                       "stored_days": int(stored.max()) if len(stored) else 0, "inferred": False,
                       "label": first_text(g, "champion_label"), "won_from": first_text(g, "won_from"), "won_time": first_text(g, "won_time"),
                       "won_rating": first_text(g, "won_rating"), "notes": first_text(g, "notes")})
    for i, gp in enumerate(groups):
        if pd.isna(gp["lost"]) and i + 1 < len(groups):
            gp["lost"], gp["inferred"] = groups[i + 1]["won"], True
        gp["current"] = pd.isna(gp["lost"])
        gp["days"] = max(((LATEST_DATE if gp["current"] else gp["lost"]) - gp["won"]).days, 0)
    return groups

def title_defenses_for(group):
    if title_defenses_df.empty: return title_defenses_df
    d = title_defenses_df[title_defenses_df["reign_id"].isin(group["row_ids"])].copy()
    keys = [c for c in ["opponent_id", "opponent_label", "event_name", "event_date"] if c in d]
    if keys: d = d.drop_duplicates(subset=keys)
    return d.sort_values("event_date", na_position="last") if "event_date" in d else d

def group_members(member_df, group_id, group_key):
    if member_df.empty or group_key not in member_df.columns or "wrestler_id" not in member_df.columns: return []
    rows = member_df[member_df[group_key].astype(str) == str(group_id)]
    out = []
    for _, member in rows.iterrows():
        name = wrestler_name_by_id.get(str(member.get("wrestler_id")), f"Wrestler ID {member.get('wrestler_id')}")
        status = clean(member.get("membership_status"), "CONFIRMED")
        role = clean(member.get("role"))
        suffix = f" — {role}" if role and role.lower() not in {"none", "nan"} else ""
        if status not in {"CONFIRMED", "ACTIVE"}: suffix += f" [{status}]"
        out.append(name + suffix)
    return out

if "navigation_page" not in st.session_state:
    st.session_state["navigation_page"] = "Dashboard"

with st.sidebar:
    if LOGO_PATH.exists():
        st.image(str(LOGO_PATH), width="stretch")
    else:
        st.markdown('<div class="eyebrow">CEW DATABASE</div><div style="font-family:Barlow Condensed;font-size:2rem;font-weight:800;margin:2px 0 4px">🔥 INCINERATOR</div>', unsafe_allow_html=True)
    
    st.markdown('<div style="color:#656974;font-size:.72rem;letter-spacing:1px;font-weight:700;margin:14px 0 4px">THE WRESTLING RECORD</div>', unsafe_allow_html=True)
    
    pages = ["Dashboard", "Match Explorer", "Wrestler Directory", "Events & FUSION", "Championships", "Teams & Factions", "Data Review"]
    
    st.markdown('<div class="nav-container">', unsafe_allow_html=True)
    for p in pages:
        button_label = p.upper()
        if st.session_state["navigation_page"] == p:
            st.markdown(f'**{button_label}**', unsafe_allow_html=True)
        else:
            if st.button(button_label, key=f"nav_btn_{p}", width="stretch"):
                st.session_state["navigation_page"] = p
                st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)
    st.divider()
    st.caption("READ-ONLY ARCHIVE")
    st.caption(f"Database: {DATABASE.name}")

page = st.session_state["navigation_page"]
if page not in pages:
    page = "Dashboard"
    st.session_state["navigation_page"] = page

st.markdown('<div class="hero"><div class="hero-title">CONTINENTAL ELITE WRESTLING</div><div class="hero-sub">INCINERATOR · WRESTLERS · MATCHES · FUSION · HISTORY · LEGACY</div></div>', unsafe_allow_html=True)

if page == "Dashboard":
    st.markdown("## THE ARCHIVE AT A GLANCE")
    a,b,c,d = st.columns(4)
    with a: metric("Wrestler profiles",len(profiles),True)
    with b: metric("Recorded matches",len(matches))
    with c: metric("Match history rows",len(history))
    with d: metric("Teams tracked",len(teams))
    st.markdown("## Latest results")
    if not matches.empty:
        latest = matches.copy()
        sortcols = [c for c in ["event_date","match_number"] if c in latest]
        if sortcols: latest = latest.sort_values(sortcols,ascending=[False]*len(sortcols),na_position="last")
        for _,r in latest.head(5).iterrows(): match_card(r)
    else: st.info("No match records are available yet.")
    st.markdown("## Find your next rabbit hole")
    x,y,z = st.columns(3)
    with x:
        st.markdown("**MATCH EXPLORER**\n\nSearch results by wrestler, event, finish or match type.")
        if st.button("Explore matches",width="stretch",key="dash_to_explorer"):
            st.session_state["navigation_page"] = "Match Explorer"
            st.rerun()
    with y:
        st.markdown("**WRESTLER DIRECTORY**\n\nBrowse career records and connected match history.")
        if st.button("Browse wrestlers",width="stretch",key="dash_to_directory"):
            st.session_state["navigation_page"] = "Wrestler Directory"
            st.rerun()
    with z:
        st.markdown("**DATA REVIEW**\n\nIdentify records flagged for a closer look.")
        if st.button("Review flagged data",width="stretch",key="dash_to_review"):
            st.session_state["navigation_page"] = "Data Review"
            st.rerun()

elif page == "Match Explorer":
    st.markdown("## Match Explorer")
    st.caption("Search match details AND linked participant names.")
    if matches.empty: st.info("No matches found.")
    else:
        df = matches.copy()
        f1, f2, f3 = st.columns(3)
        with f1: query = st.text_input("Search match / wrestler / event",placeholder="e.g. Giulia, FUSION EP 5, Dogs…")
        with f2:
            types = sorted(df.match_type.dropna().astype(str).unique()) if "match_type" in df else []
            chosen_type = st.selectbox("Match type",["All types","One on one"]+types)
        with f3:
            shows = sorted(df.side.dropna().astype(str).unique()) if "side" in df else []
            chosen_show = st.selectbox("Show",["All shows"]+shows)
        f4, f5 = st.columns(2)
        with f4:
            events = sorted(df.event.dropna().astype(str).unique()) if "event" in df else []
            chosen_event = st.selectbox("Event",["All events"]+events)
        with f5: flagged_only = st.checkbox("Only records flagged for review")
        if query.strip():
            query_terms = [t for t in re.findall(r"[a-z0-9]+", query.casefold()) if t not in {"vs", "v", "versus", "and", "the"}]
            participants = table(tables, "match_participants")
            wrestlers = table(tables, "wrestlers")
            aliases = table(tables, "name_aliases")
            linked_text = {}
            if not participants.empty and "match_id" in participants.columns:
                pm = participants.copy()
                if not wrestlers.empty and "wrestler_id" in pm and "id" in wrestlers and "canonical_name" in wrestlers:
                    name_map = wrestlers.set_index("id")["canonical_name"].to_dict()
                    pm["_linked_name"] = pm["wrestler_id"].map(name_map).fillna("")
                else:
                    pm["_linked_name"] = ""
                if not aliases.empty and {"wrestler_id", "alias"}.issubset(aliases.columns):
                    alias_map = aliases.groupby("wrestler_id")["alias"].apply(lambda x: " ".join(x.dropna().astype(str))).to_dict()
                    pm["_aliases"] = pm["wrestler_id"].map(alias_map).fillna("")
                else:
                    pm["_aliases"] = ""
                for mid, group in pm.groupby("match_id", dropna=False):
                    bits = []
                    for col in ["source_label", "team_name", "_linked_name", "_aliases", "result", "parse_note"]:
                        if col in group.columns:
                            bits.extend(group[col].dropna().astype(str).tolist())
                    linked_text[str(mid)] = " ".join(bits)
            searchable_cols = [c for c in ["match_card", "result", "finish", "event", "venue", "match_type", "commentary"] if c in df.columns]
            keep = []
            for _, match_row in df.iterrows():
                bits = [str(match_row.get(c, "") or "") for c in searchable_cols]
                bits.append(linked_text.get(str(match_row.get("id", "")), ""))
                text_blob = re.sub(r"[^a-z0-9]+", " ", " ".join(bits).casefold())
                keep.append(bool(query_terms) and all(term in text_blob for term in query_terms))
            df = df.loc[pd.Series(keep, index=df.index)]
        if chosen_type == "One on one":
            card = df.match_card.fillna("").astype(str).str.upper()
            team = df.match_type.fillna("").astype(str).str.upper().str.contains(r"TAG|TRIOS|\bMAN\b|TORNADO|THREAT|\bWAY\b")
            df = df[(card.str.count(r"\bVS\b") == 1) & ~card.str.contains("&", regex=False) & ~team]
        elif chosen_type != "All types" and "match_type" in df: df = df[df.match_type.astype(str)==chosen_type]
        if chosen_show != "All shows" and "side" in df: df = df[df.side.astype(str)==chosen_show]
        if chosen_event != "All events" and "event" in df: df = df[df.event.astype(str)==chosen_event]
        if flagged_only and "review_required" in df: df = df[df.review_required.fillna(0).astype(str).isin(["1","True","true"])]
        sc=[c for c in ["event_date","match_number"] if c in df]
        if sc: df=df.sort_values(sc,ascending=[False]*len(sc),na_position="last")
        st.markdown(f'**{len(df)} MATCHES IN VIEW**',unsafe_allow_html=True)
        size=st.selectbox("Results per page", [20, 40, 80], index=1); n=max(1,(len(df)+size-1)//size)
        pg=st.number_input("Page",min_value=1,max_value=n,value=1,step=1)
        for _,r in df.iloc[(int(pg)-1)*size:int(pg)*size].iterrows(): match_card(r)
        if df.empty: st.info("No matches fit those filters. Try clearing one or more filters.")

elif page == "Wrestler Directory":
    st.markdown("## Wrestler Directory"); st.caption("Career records connected to the match-history archive.")
    if profiles.empty: st.info("No profiles found.")
    else:
        df=profiles.copy(); q=st.text_input("Search the roster",placeholder="Search a wrestler's name…")
        status=st.selectbox("Roster status",["Everyone","Active roster","Alumni / inactive"])
        if q: df=df[df.canonical_name.fillna("").astype(str).str.contains(q,case=False,regex=False)]
        if status!="Everyone" and "active" in df: df=df[df.active.fillna(0).astype(int)==(1 if status=="Active roster" else 0)]
        sort=st.selectbox("Sort by",["Name","Most matches","Most wins","Win percentage","Highest average rating"])
        col={"Name":"canonical_name","Most matches":"total_matches","Most wins":"wins","Win percentage":"win_percentage","Highest average rating":"average_match_rating"}[sort]
        if col in df: df=df.sort_values(col,ascending=(sort=="Name"),na_position="last")
        st.caption(f"{len(df)} wrestlers")
        for idx in range(0,len(df),2):
            cols=st.columns(2)
            for j in range(2):
                if idx+j>=len(df): continue
                r=df.iloc[idx+j]; name=clean(r.get("canonical_name"),"Unknown wrestler")
                with cols[j]:
                    st.markdown(f'<div class="profile-card"><div style="float:right" class="profile-sub">{"ACTIVE" if clean(r.get("active"),"0")=="1" else "ALUMNI / INACTIVE"}</div><div class="profile-name">{esc(name)}</div><div class="profile-sub">{esc(clean(r.get("teams"),"No team recorded"))} · {esc(clean(r.get("factions"),"No faction recorded"))}</div><div style="margin-top:10px;font-size:.85rem"><b>{esc(clean(r.get("wins"),"0"))}</b>–<b>{esc(clean(r.get("losses"),"0"))}</b>–<b>{esc(clean(r.get("draws"),"0"))}</b> W / L / D · <b>{esc(clean(r.get("total_matches"),"0"))}</b> matches</div><div style="color:#9ca3af;font-size:.78rem;margin-top:4px">Win percentage: {esc(clean(r.get("win_percentage"),"0"))}% · NC: {esc(clean(r.get("no_contests"),"0"))}</div>',unsafe_allow_html=True)
                    with st.expander(f"Career details · {name}"):
                        st.write(f"Debut: {datefmt(r.get('debut_date'))}")
                        st.write(f"Departure: {datefmt(r.get('departure_date')) if clean(r.get('departure_date')) else 'Not recorded'}")
                        st.write(f"Current / longest win streak: {clean(r.get('current_win_streak'),'0')} / {clean(r.get('longest_win_streak'),'0')}")
                        st.write(f"Average / highest rating: {clean(r.get('average_match_rating'),'Not rated')} / {clean(r.get('highest_match_rating'),'Not rated')}")
                                                # Build history dynamically from match_participants
                        parts = table(tables, "match_participants")
                        if not parts.empty and "wrestler_id" in parts:
                            user_parts = parts[parts.wrestler_id.astype(str) == str(r.get("wrestler_id"))]
                            h = matches[matches.id.isin(user_parts.match_id)].copy()
                            
                            # Add the result from the participant table
                            result_map = user_parts.set_index('match_id')['result'].to_dict()
                            h['wrestler_result'] = h['id'].map(result_map)
                            
                            st.markdown("Recent match history")
                            sortcols = [c for c in ["event_date", "match_number"] if c in h]
                            if sortcols:
                                h = h.sort_values(sortcols, ascending=[False]*len(sortcols), na_position="last")
                            
                            for _, mr in h.head(5).iterrows():
                                match_card(mr)
                    st.markdown('</div>', unsafe_allow_html=True)

elif page == "Events & FUSION":
    st.markdown("## Events & FUSION"); st.caption("Browse the CEW calendar by event and show type.")
    if matches.empty: st.info("No event records found.")
    else:
        ev=matches.copy(); side=st.selectbox("Show category",["All","FUSION","PPV","Other"])
        if side!="All" and "side" in ev:
            ev=ev[~ev.side.astype(str).str.upper().isin(["FUSION","PPV"])] if side=="Other" else ev[ev.side.astype(str).str.upper()==side]
        if all(c in ev for c in ["event","event_date","side","venue","id"]):
            summary=ev.groupby(["event","event_date","side","venue"],dropna=False).agg(Matches=("id","count")).reset_index().sort_values("event_date",ascending=False,na_position="last")
            for _,e in summary.iterrows():
                en=clean(e.get("event"),"Unnamed event")
                with st.expander(f"{en} · {datefmt(e.get('event_date'))} · {clean(e.get('Matches'),'0')} matches"):
                    st.write(f"Show: {clean(e.get('side'),'—')} | Venue: {clean(e.get('venue'),'Not recorded')}")
                    subset=ev[ev.event.astype(str)==en]
                    subset=subset[subset.event_date.astype(str)==str(clean(e.get("event_date")))]
                    if "match_number" in subset: subset=subset.sort_values("match_number")
                    for _,r in subset.iterrows(): match_card(r)
        else: st.info("The event fields required to group episodes are not available.")
elif page == "Championships":
    st.markdown("## 🏆 CEW Championships")
    st.caption(f"Current champions and full title histories, up to {datefmt(LATEST_DATE)}.")
    champs = table(tables, "Championships")
    if title_reigns_df.empty:
        st.info("No title reigns found in the database.")
    else:
        # Team names come from the Teams / Factions tables (a champion group fully inside a team = that team).
        group_sets = {}
        for mdf, gdf, key, namecol in ((team_members, teams, "team_id", "team_name"), (faction_members, factions, "faction_id", "faction_name")):
            if mdf.empty or gdf.empty or key not in mdf or "wrestler_id" not in mdf: continue
            gname = {str(r["id"]): clean(r.get(namecol)) for _, r in gdf.iterrows()}
            for _, m in mdf.iterrows():
                if gname.get(str(m.get(key))): group_sets.setdefault(gname[str(m.get(key))], set()).add(str(m.get("wrestler_id")))
        # Manual fixes for reigns the membership tables cannot resolve: (title id, champion id) -> (label, subtitle)
        LABEL_OVERRIDES = {("5", "1"): ("THE DOGS", "Gabe Kidd & Clark Connors")}

        def reign_label(title_id, title_name, ids, label=""):
            names = [wrestler_name_by_id.get(i, f"Wrestler #{i}") for i in ids]
            if label: return label, (" & ".join(names) if len(ids) > 1 else "")
            team_title = bool(re.search(r"TAG|TRIOS", title_name.upper())) or len(ids) > 1
            if not team_title: return names[0], ""
            if len(ids) == 1 and (str(title_id), ids[0]) in LABEL_OVERRIDES: return LABEL_OVERRIDES[(str(title_id), ids[0])]
            fits = sorted((len(v), k) for k, v in group_sets.items() if set(ids) <= v)
            if fits and len(ids) > 1: return fits[0][1], " & ".join(names)
            if fits and len(fits) == 1: return fits[0][1], f"Champion of record: {names[0]}"
            return " & ".join(names), ""

        def defense_line(d):
            opp = wrestler_name_by_id.get(str(d.get("opponent_id")), "Unknown opponent")
            if clean(d.get("opponent_label")): opp = clean(d.get("opponent_label"))
            bits = [f"vs. **{esc(opp)}**", f"on **{datefmt(d.get('event_date'))}**", f"at **{esc(clean(d.get('event_name'), 'Unknown event'))}**"]
            line = " ".join(bits)
            if clean(d.get("match_time")): line += f" — {esc(clean(d.get('match_time')))} mins"
            if clean(d.get("star_rating")): line += f" — ⭐ {esc(clean(d.get('star_rating')))}"
            if clean(d.get("note")): line += f" — *{esc(clean(d.get('note')))}*"
            return line

        def won_text(gp):
            bits = []
            if gp.get("won_from"): bits.append(f"won from {gp['won_from']}")
            if gp.get("won_time"): bits.append(f"{gp['won_time']} mins")
            if gp.get("won_rating"): bits.append(f"⭐ {gp['won_rating']}")
            return " · ".join(bits)

        def render_title(title_id, title_name):
            st.markdown(f"### {title_name}")
            groups = title_groups(title_id)
            if not groups: st.info("No reigns recorded for this title."); return
            cur = groups[-1]
            if not cur["current"]:
                st.info(f"Vacant since {datefmt(cur['lost'])}.")
            else:
                label, sub = reign_label(title_id, title_name, cur["ids"], cur["label"])
                sub_html = f'<div style="color:#9ca3af;font-size:.85rem;margin-top:2px">{esc(sub)}</div>' if sub else ""
                st.markdown(f'<div class="profile-card"><div class="profile-name">👑 {esc(label)}</div>{sub_html}'
                            f'<div class="profile-sub">Won at {esc(cur["event"])} on {esc(datefmt(cur["won"]))} · <b>{cur["days"]} Days Held</b> · Reign #{len(groups)}</div>'
                            + (f'<div class="profile-sub" style="margin-top:4px">{esc(won_text(cur))}</div>' if won_text(cur) else "")
                            + (f'<div class="profile-sub" style="margin-top:4px"><i>{esc(cur["notes"])}</i></div>' if cur["notes"] else "") + '</div>', unsafe_allow_html=True)
                cur_def = title_defenses_for(cur)
                with st.expander(f"🛡️ View Defenses ({len(cur_def)})"):
                    if cur_def.empty: st.write("No defenses recorded yet.")
                    for _, d in cur_def.iterrows(): st.write("• " + defense_line(d))
            longest = max(groups, key=lambda g: g["days"])
            total_def = sum(len(title_defenses_for(g)) for g in groups)
            st.caption(f"{len(groups)} reign{'s' if len(groups) != 1 else ''} · {total_def} recorded defenses · Longest reign: {reign_label(title_id, title_name, longest['ids'], longest['label'])[0]} ({longest['days']} days)")
            with st.expander(f"📜 View Full Title History ({len(groups)})"):
                for k, gp in enumerate(reversed(groups)):
                    label, _sub = reign_label(title_id, title_name, gp["ids"], gp["label"])
                    end_txt = "Current" if gp["current"] else datefmt(gp["lost"])
                    status = "Active" if gp["current"] else "Ended"
                    st.markdown(f"**#{len(groups) - k} · {esc(label)}** ({datefmt(gp['won'])} – {end_txt}) — {gp['days']} Days — *{status}*")
                    if won_text(gp): st.caption("🏆 Won " + won_text(gp).replace("won from ", "from ", 1))
                    if gp["notes"]: st.caption("📝 " + gp["notes"])
                    for _, d in title_defenses_for(gp).iterrows(): st.caption("🛡️ " + defense_line(d))

        named = set()
        if not champs.empty:
            order = champs.assign(_b=champs.get("brand", pd.Series("", index=champs.index)).fillna("")).sort_values(["_b", "id"])
            for _, c in order.iterrows():
                named.add(str(c.get("id")))
                render_title(c.get("id"), clean(c.get("title_name"), "Unknown Title"))
                st.divider()
        unnamed = [t for t in sorted(title_reigns_df["championship_id"].dropna().unique()) if str(t) not in named]
        if unnamed:
            st.caption(f"{len(unnamed)} title records with no name in the Championships table are hidden (ids {', '.join('#' + str(int(t)) for t in unnamed)}); they look like old duplicates. See Data Review.")
            if st.checkbox("Show these unnamed title records"):
                for t in unnamed:
                    render_title(t, f"UNNAMED TITLE #{int(t)}")
                    st.divider()
elif page == "Teams & Factions":
    st.markdown("## Teams & Factions")
    st.caption("Tag Teams and Factions pulled directly from the CEW archive.")

    # --- IMAGE MAPPING (Matched exactly to your GitHub filenames) ---
    def get_team_logo(name):
        name_lower = name.lower()
        if "dogs" in name_lower: return "DOGS.png"
        if "don callis" in name_lower or "dcf" in name_lower: return "DCF.png"
        if "death juries" in name_lower: return "DEATH JURIES.png"
        if "fraxiom" in name_lower: return "FRAXIOM.png"
        if "neo genesis" in name_lower: return "NEO GENESIS.png"
        if "krieger" in name_lower: return "KRIEGER.png"
        if "grizzled" in name_lower or "gyv" in name_lower: return "GYV.png"
        if "sinner" in name_lower: return "SINNER & SAINTS.png"
        if "rascalz" in name_lower: return "RASCALZ.png"
        if "vanity" in name_lower: return "VANITY PROJECT.png"
        return None

        # --- HELPER TO RENDER LOGO OR PLACEHOLDER ---
    def render_logo(name, logo_file):
        import base64, os
        if logo_file and os.path.exists(logo_file): return f'<img src="data:image/png;base64,{base64.b64encode(open(logo_file, "rb").read()).decode()}" style="width: 100%; max-height: 120px; object-fit: contain; margin-bottom: 15px;">'
        return f'<div style="background: #1f2229; padding: 20px; text-align: center; color: #6b7280; font-family: Barlow Condensed; font-weight: 700; font-size: 1.2rem; margin-bottom: 15px;">{esc(name).upper()}</div>'

        # --- FETCH FACTIONS ---
    all_factions = []
    if not factions.empty:
        for _, r in factions.sort_values("faction_name").iterrows():
            all_factions.append({
                "name": clean(r.get("faction_name"), "Unnamed faction"),
                "status": clean(r.get("status"), "ACTIVE" if clean(r.get("active"), "0") == "1" else "FORMER / INACTIVE"),
                "members": group_members(faction_members, r.get("id"), "faction_id"),
                "notes": clean(r.get("notes"))
            })
    # --- FETCH TEAMS ---
    all_teams = []
    if not teams.empty:
        for _, r in teams.sort_values("team_name").iterrows():
            all_teams.append({
                "name": clean(r.get("team_name"), "Unnamed team"),
                "status": clean(r.get("status"), "ACTIVE" if clean(r.get("active"), "0") == "1" else "FORMER / INACTIVE"),
                "members": group_members(team_members, r.get("id"), "team_id"),
                "notes": clean(r.get("notes"))
            })

    left, right = st.columns(2)

    # --- LEFT COLUMN: TAG TEAMS ---
    # --- LEFT COLUMN: TAG TEAMS ---
    with left:
        st.markdown("### Teams")
        if not all_teams:
            st.info("No tag teams recorded.")
        else:
            for g in all_teams:
                m_list = g["members"] if g["members"] else ["None"]
                logo_file = get_team_logo(g["name"])
                
                with st.container():
                    if logo_file:
                        import base64
                        try:
                            with open(logo_file, "rb") as f:
                                encoded = base64.b64encode(f.read()).decode()
                            st.markdown(f'<div style="text-align:center;"><img src="data:image/png;base64,{encoded}" style="width: 100%; border-radius: 8px; margin-bottom: 10px;"></div>', unsafe_allow_html=True)
                        except Exception:
                            st.markdown(f'<div style="background: #1f2229; padding: 20px; text-align: center; font-weight: 700; color: #6b7280;">{esc(g["name"]).upper()}</div>', unsafe_allow_html=True)
                    else:
                        st.markdown(f'<div style="background: #1f2229; padding: 20px; text-align: center; font-weight: 700; color: #6b7280;">{esc(g["name"]).upper()}</div>', unsafe_allow_html=True)
                    
                    st.markdown(f"<div style='text-align:center; font-size:1.1rem; font-weight:700; margin-bottom:5px;'>{'<br>'.join(esc(m) for m in m_list)}</div>", unsafe_allow_html=True)
                    st.markdown(f"<div style='text-align:center; color:#9ca3af; font-size:0.85rem; border-top:1px solid #30323b; padding-top:8px;'>{esc(g['status'])}</div>", unsafe_allow_html=True)
                    st.divider()

    # --- RIGHT COLUMN: FACTIONS ---
    with right:
        st.markdown("### Factions")
        if not all_factions:
            st.info("No faction records found.")
        else:
            for g in all_factions:
                m_list = g["members"] if g["members"] else ["None"]
                logo_file = get_team_logo(g["name"])
                
                with st.container():
                    if logo_file:
                        import base64
                        try:
                            with open(logo_file, "rb") as f:
                                encoded = base64.b64encode(f.read()).decode()
                            st.markdown(f'<div style="text-align:center;"><img src="data:image/png;base64,{encoded}" style="width: 100%; border-radius: 8px; margin-bottom: 10px;"></div>', unsafe_allow_html=True)
                        except Exception:
                            st.markdown(f'<div style="background: #1f2229; padding: 20px; text-align: center; font-weight: 700; color: #6b7280;">{esc(g["name"]).upper()}</div>', unsafe_allow_html=True)
                    else:
                        st.markdown(f'<div style="background: #1f2229; padding: 20px; text-align: center; font-weight: 700; color: #6b7280;">{esc(g["name"]).upper()}</div>', unsafe_allow_html=True)
                    
                    st.markdown(f"<div style='text-align:center; font-size:1.1rem; font-weight:700; margin-bottom:5px;'>{'<br>'.join(esc(m) for m in m_list)}</div>", unsafe_allow_html=True)
                    st.markdown(f"<div style='text-align:center; color:#9ca3af; font-size:0.85rem; border-top:1px solid #30323b; padding-top:8px;'>{esc(g['status'])}</div>", unsafe_allow_html=True)
                    st.divider()
elif page == "Data Review":
    st.markdown("## Data Review"); st.caption("Review flags are read from the database; this page does not auto-correct records.")
    flagged=matches.copy()
    if "review_required" in flagged: flagged=flagged[flagged.review_required.fillna(0).astype(str).isin(["1","True","true"])]
    audit=table(tables,"participant_audit"); a,b=st.columns(2)
    with a: metric("Matches flagged",len(flagged),True)
    with b: metric("Participant audit issues",len(audit))
    if not flagged.empty:
        st.markdown("### Matches requiring review")
        for _,r in flagged.iterrows():
            match_card(r)
            if clean(r.get("review_reason")): st.caption(f"Review note: {clean(r.get('review_reason'))}")
    else: st.success("No matches are currently flagged through the match-level review field.")
    if not audit.empty: st.markdown("### Participant audit log"); st.dataframe(audit,width="stretch",hide_index=True)
    st.markdown("### Automatic data-health checks")
    st.caption("Computed live from the database. These are read-only reports; nothing is auto-corrected.")
    parts = table(tables, "match_participants"); checks = {}
    if not matches.empty:
        has_parts = not parts.empty and "match_id" in parts
        checks["Matches with no linked wrestlers"] = matches[~matches["id"].isin(parts["match_id"])] if has_parts else matches.iloc[0:0]
        dupe_cols = [c for c in ["event", "event_date", "match_card"] if c in matches]
        if len(dupe_cols) == 3: checks["Possible duplicate matches (same event, date and card)"] = matches[matches.duplicated(dupe_cols, keep=False)].sort_values(dupe_cols)
        if "rating" in matches: checks["Matches with no rating"] = matches[matches["rating"].isna()]
        if "finish" in matches: checks["Matches with no finish recorded"] = matches[matches["finish"].fillna("").astype(str).str.strip() == ""]
        if has_parts: checks["Participant rows pointing at missing matches"] = parts[~parts["match_id"].isin(matches["id"])]
    if not title_reigns_df.empty:
        stale, mismatch = [], []
        for tid in sorted(title_reigns_df["championship_id"].dropna().unique()):
            for gp in title_groups(tid):
                who = " & ".join(wrestler_name_by_id.get(i, i) for i in gp["ids"])
                if gp["inferred"]: stale.append({"title_id": int(tid), "champion": who, "won": gp["won"].date(), "implied_end": gp["lost"].date()})
                elif not gp["current"] and gp["stored_days"] and abs(gp["stored_days"] - gp["days"]) > 1:
                    mismatch.append({"title_id": int(tid), "champion": who, "won": gp["won"].date(), "lost": gp["lost"].date(), "stored_days": gp["stored_days"], "days_from_dates": gp["days"]})
        overlap = []
        for tid in sorted(title_reigns_df["championship_id"].dropna().unique()):
            gl = title_groups(tid)
            for a, b in zip(gl, gl[1:]):
                if not a["current"] and not a["inferred"] and a["lost"] > b["won"]:
                    overlap.append({"title_id": int(tid), "champion": a["label"] or " & ".join(wrestler_name_by_id.get(i, i) for i in a["ids"]), "won": a["won"].date(), "recorded_end": a["lost"].date(),
                                    "next_champion_won": b["won"].date()})
        checks["Reigns that overlap the next champion's reign (fix lost_date)"] = pd.DataFrame(overlap)
        checks["Reigns with no end date, ended by the next champion (fix lost_date/status)"] = pd.DataFrame(stale)
        checks["Reigns whose stored days_held disagrees with their dates"] = pd.DataFrame(mismatch)
        champ_ids = set(table(tables, "Championships")["id"].astype(str)) if not table(tables, "Championships").empty else set()
        checks["Titles with reigns but no name in Championships"] = pd.DataFrame({"title_id": [int(t) for t in sorted(title_reigns_df["championship_id"].dropna().unique()) if str(t) not in champ_ids]})
    for label, frame in checks.items():
        with st.expander(f"{label} · {len(frame)}"):
            if frame.empty: st.success("None found.")
            else:
                shown = [c for c in ["id", "match_id", "match_number", "event", "event_date", "match_card", "source_label"] if c in frame] or list(frame.columns)
                st.dataframe(frame[shown], hide_index=True)

st.divider()
st.markdown('<div style="text-align:center;color:#6b7280;font-size:.78rem;letter-spacing:1px">🔥 INCINERATOR · CEW RECORDS<br>READ-ONLY ARCHIVE</div>',unsafe_allow_html=True)
