import os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st
from supabase import create_client

st.set_page_config(page_title="Americana de Pádel", page_icon="🎾", layout="centered")

REFRESH_SECONDS = 5
TZ = ZoneInfo("Europe/Madrid")
MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}

PLAYERS = ["Sergio", "Antonio", "Xavi", "Marc", "Capi", "José", "Íñigo", "Rob", "Álvaro", "Dany"]
ROUNDS = [
    {"n": 1, "time": "10:00–10:20", "rests": ["Sergio", "José"], "matches": [
        {"id": "v2_r1_p1", "court": "Pista 1", "a": ["Xavi", "Dany"], "b": ["Antonio", "Marc"]},
        {"id": "v2_r1_p3", "court": "Pista 3", "a": ["Capi", "Álvaro"], "b": ["Íñigo", "Rob"]}]},
    {"n": 2, "time": "10:20–10:40", "rests": ["Antonio", "Íñigo"], "matches": [
        {"id": "v2_r2_p1", "court": "Pista 1", "a": ["Marc", "Dany"], "b": ["Sergio", "Álvaro"]},
        {"id": "v2_r2_p3", "court": "Pista 3", "a": ["José", "Rob"], "b": ["Xavi", "Capi"]}]},
    {"n": 3, "time": "10:40–11:00", "rests": ["Xavi", "Rob"], "matches": [
        {"id": "v2_r3_p1", "court": "Pista 1", "a": ["Marc", "Capi"], "b": ["Antonio", "José"]},
        {"id": "v2_r3_p3", "court": "Pista 3", "a": ["Íñigo", "Álvaro"], "b": ["Sergio", "Dany"]}]},
    {"n": 4, "time": "11:00–11:20", "rests": ["Marc", "Álvaro"], "matches": [
        {"id": "v2_r4_p1", "court": "Pista 1", "a": ["Capi", "Dany"], "b": ["Sergio", "Rob"]},
        {"id": "v2_r4_p3", "court": "Pista 3", "a": ["Antonio", "Íñigo"], "b": ["Xavi", "José"]}]},
    {"n": 5, "time": "11:20–11:40", "rests": ["Capi", "Dany"], "matches": [
        {"id": "v2_r5_p1", "court": "Pista 1", "a": ["Antonio", "Xavi"], "b": ["José", "Álvaro"]},
        {"id": "v2_r5_p3", "court": "Pista 3", "a": ["Sergio", "Íñigo"], "b": ["Marc", "Rob"]}]},
]
FINAL_TIME = "11:40–12:00"
FINAL_ID = "v2_final"
ALL_MATCHES = [m for r in ROUNDS for m in r["matches"]]
TOTAL = len(ALL_MATCHES)

st.markdown("""
<style>
.block-container {padding-top: 1.5rem; max-width: 760px;}
.score {font-size: 1.6rem; font-weight: 700; text-align: center; letter-spacing: .05em;}
.team {font-size: .95rem;}
.win {font-weight: 700;}
.pending {color: #888; font-style: italic;}
</style>
""", unsafe_allow_html=True)


# ---------- Datos ----------
def _credentials():
    """Devuelve (url, key, motivo_del_fallo)."""
    try:
        url = str(st.secrets["supabase"]["url"]).strip()
        key = str(st.secrets["supabase"]["anon_key"]).strip()
    except Exception as e:
        url, key = os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_ANON_KEY")
        if not url or not key:
            return None, None, f"No se pudo leer [supabase] url/anon_key de secrets.toml ({type(e).__name__}: {e}). Carpeta de ejecución: {os.getcwd()}"
    url = url.split("/rest/v1")[0].rstrip("/")
    return url, key, None


@st.cache_resource
def _client(url, key):
    return create_client(url, key)


def db():
    """Devuelve (cliente, error). No se cachean los fallos de configuración."""
    url, key, err = _credentials()
    if err:
        return None, err
    try:
        return _client(url, key), None
    except Exception as e:
        return None, f"No se pudo crear el cliente de Supabase ({type(e).__name__}: {e})"


def has_score(r):
    return bool(r) and r.get("score_a") is not None and r.get("score_b") is not None


def load(client):
    rows = client.table("padel_results").select("*").execute().data
    valid = {m["id"] for m in ALL_MATCHES} | {FINAL_ID}
    return {r["match_id"]: r for r in rows if r["match_id"] in valid}


def save(client, match_id, a, b):
    client.table("padel_results").upsert({
        "match_id": match_id, "score_a": int(a), "score_b": int(b),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }).execute()


def delete(client, match_id):
    client.table("padel_results").delete().eq("match_id", match_id).execute()


def edit_pin():
    try:
        return str(st.secrets.get("edit_pin", "") or "")
    except Exception:
        return os.getenv("EDIT_PIN", "")


def make_standings(results):
    data = {p: {"Jugador": p, "PJ": 0, "G": 0, "E": 0, "P": 0, "GF": 0, "GC": 0} for p in PLAYERS}
    for m in ALL_MATCHES:
        r = results.get(m["id"])
        if not has_score(r):
            continue
        sa, sb = int(r["score_a"]), int(r["score_b"])
        for team, gf, gc in ((m["a"], sa, sb), (m["b"], sb, sa)):
            for p in team:
                d = data[p]
                d["PJ"] += 1
                d["GF"] += gf
                d["GC"] += gc
                d["G" if gf > gc else "P" if gf < gc else "E"] += 1
    df = pd.DataFrame([{**v, "Dif.": v["GF"] - v["GC"]} for v in data.values()])
    df = df.sort_values(["GF", "Dif.", "Jugador"], ascending=[False, False, True]).reset_index(drop=True)
    # Posición compartida si empatan en GF y diferencia
    pos, last = [], None
    for i, row in df.iterrows():
        key = (row["GF"], row["Dif."])
        pos.append(pos[-1] if key == last else i + 1)
        last = key
    df.insert(0, "Pos.", [f"{MEDALS.get(p, '')} {p}".strip() if df["GF"].sum() else str(p) for p in pos])
    return df


def final_match(ranking):
    """Final: 1.º + 4.º contra 2.º + 3.º de la clasificación (parejas equilibradas)."""
    top = list(ranking["Jugador"][:4])
    return {"id": FINAL_ID, "court": "Pista 1 · Final", "a": [top[0], top[3]], "b": [top[1], top[2]]}


# ---------- Vistas ----------
def match_card(client, m, results, can_edit):
    old = results.get(m["id"])
    done = has_score(old)
    sa_old, sb_old = (int(old["score_a"]), int(old["score_b"])) if done else (0, 0)
    team_a, team_b = " / ".join(m["a"]), " / ".join(m["b"])
    wa, wb = (" win" if done and sa_old > sb_old else ""), (" win" if done and sb_old > sa_old else "")

    with st.container(border=True):
        st.caption(f"🎾 {m['court']}")
        c1, c2, c3 = st.columns([5, 3, 5], vertical_alignment="center")
        c1.markdown(f"<div class='team{wa}'>{team_a}</div>", unsafe_allow_html=True)
        c2.markdown(f"<div class='score'>{f'{sa_old} – {sb_old}' if done else '– : –'}</div>", unsafe_allow_html=True)
        c3.markdown(f"<div class='team{wb}' style='text-align:right'>{team_b}</div>", unsafe_allow_html=True)

        if not can_edit:
            return
        with st.expander("Editar resultado" if done else "Introducir resultado"):
            # La clave incluye el marcador guardado: si otra persona lo cambia, el formulario se refresca.
            with st.form(f"form_{m['id']}_{sa_old}_{sb_old}_{done}", border=False):
                x, y = st.columns(2)
                sa = x.number_input(team_a, 0, 99, sa_old, 1)
                sb = y.number_input(team_b, 0, 99, sb_old, 1)
                b1, b2 = st.columns(2)
                ok = b1.form_submit_button("💾 Guardar", type="primary", width="stretch")
                rm = b2.form_submit_button("🗑️ Borrar", disabled=not done, width="stretch")
            if ok or rm:
                try:
                    save(client, m["id"], sa, sb) if ok else delete(client, m["id"])
                    st.rerun()
                except Exception as e:
                    st.error(f"No se pudo guardar: {e}")


def tab_ranking(results, completed):
    ranking = make_standings(results)
    if completed == TOTAL:
        fm, fr = final_match(ranking), results.get(FINAL_ID)
        if has_score(fr):
            win = fm["a"] if fr["score_a"] > fr["score_b"] else fm["b"] if fr["score_b"] > fr["score_a"] else None
            st.success("🏆 ¡Americana completada! Campeones: **" + " y ".join(win) + "**" if win
                       else "🏆 La final terminó en empate.")
        else:
            st.info(f"Fase de grupos completada. Final ({FINAL_TIME}): {' / '.join(fm['a'])} vs {' / '.join(fm['b'])}")
    st.dataframe(
        ranking.rename(columns={"PJ": "Jug.", "GF": "JF", "GC": "JC"}),
        hide_index=True, width="stretch",
        column_config={
            "Pos.": st.column_config.TextColumn(width="small"),
            "JF": st.column_config.NumberColumn(help="Juegos a favor"),
            "JC": st.column_config.NumberColumn(help="Juegos en contra"),
            "Dif.": st.column_config.NumberColumn(help="JF − JC", format="%+d"),
            "G": st.column_config.NumberColumn(help="Partidos ganados"),
            "E": st.column_config.NumberColumn(help="Empatados"),
            "P": st.column_config.NumberColumn(help="Perdidos"),
        },
    )
    st.caption("Cada jugador suma los juegos de su pareja. Orden: juegos a favor (JF), diferencia (Dif.) y nombre. "
               "Misma posición si empatan en JF y Dif.")


def tab_games(client, results, can_edit, completed):
    for rnd in ROUNDS:
        n_done = sum(has_score(results.get(m["id"])) for m in rnd["matches"])
        st.markdown(f"#### Ronda {rnd['n']} · {rnd['time']} {'✅' if n_done == len(rnd['matches']) else ''}")
        st.caption("😮‍💨 Descansan: " + " y ".join(rnd["rests"]))
        for m in rnd["matches"]:
            match_card(client, m, results, can_edit)
    st.markdown(f"#### 🏁 Fase final · {FINAL_TIME}")
    st.caption("Juegan los 4 primeros de la clasificación: 1.º + 4.º contra 2.º + 3.º.")
    fm = final_match(make_standings(results))
    if completed < TOTAL:
        st.info(f"Provisional según la clasificación actual: {' / '.join(fm['a'])} vs {' / '.join(fm['b'])}. "
                "Se confirma al terminar la ronda 5.")
    else:
        match_card(client, fm, results, can_edit)


def tab_player(results):
    p = st.selectbox("Jugador", PLAYERS, key="player_sel")
    for rnd in ROUNDS:
        m = next((m for m in rnd["matches"] if p in m["a"] + m["b"]), None)
        head = f"**R{rnd['n']}** · {rnd['time']} · "
        if m is None:
            st.markdown(head + "😮‍💨 descansa")
            continue
        mine, rival = (m["a"], m["b"]) if p in m["a"] else (m["b"], m["a"])
        mate = next(x for x in mine if x != p)
        r = results.get(m["id"])
        if has_score(r):
            gf, gc = (r["score_a"], r["score_b"]) if p in m["a"] else (r["score_b"], r["score_a"])
            res = f"{'✅' if gf > gc else '❌' if gf < gc else '🤝'} {gf}–{gc}"
        else:
            res = "⏳ pendiente"
        st.markdown(f"{head}{m['court']} · con **{mate}** vs {' / '.join(rival)} · {res}")
    done_all = all(has_score(results.get(m["id"])) for m in ALL_MATCHES)
    top4 = list(make_standings(results)["Jugador"][:4])
    st.markdown(f"**Final** · {FINAL_TIME} · " + ("🏁 juegas la final" if done_all and p in top4
                                                   else "🏁 la juegan los 4 primeros"))


def pin_gate():
    pin = edit_pin()
    if not pin:
        return True
    if st.session_state.get("unlocked"):
        return True
    with st.expander("🔒 Desbloquear edición"):
        val = st.text_input("PIN", type="password", key="pin_in")
        if val:
            if val == pin:
                st.session_state["unlocked"] = True
                st.rerun()
            st.error("PIN incorrecto")
    return False


# ---------- App ----------
st.title("🎾 Americana de Pádel")
st.caption("10 jugadores · Pista 1 y Pista 3 · 5 rondas de 20 min + fase final · clasificación individual en directo")

client, config_error = db()
if client is None:
    st.error("Falta configurar Supabase. Sigue las instrucciones del README incluido en el proyecto.")
    st.code(config_error)
    st.stop()

can_edit = pin_gate()


@st.fragment(run_every=REFRESH_SECONDS)
def live():
    try:
        results = load(client)
    except Exception as e:
        st.error(f"Error al consultar Supabase: {e}")
        return
    completed = sum(has_score(results.get(m["id"])) for m in ALL_MATCHES)
    st.progress(completed / TOTAL, text=f"Partidos registrados: {completed}/{TOTAL}")

    t1, t2, t3 = st.tabs(["🏆 Clasificación", "🎾 Partidos", "👤 Por jugador"])
    with t1:
        tab_ranking(results, completed)
    with t2:
        tab_games(client, results, can_edit, completed)
    with t3:
        tab_player(results)
    st.caption(f"Actualizado {datetime.now(TZ):%H:%M:%S} · se refresca solo cada {REFRESH_SECONDS} s")


live()
