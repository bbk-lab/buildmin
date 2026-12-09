"""Projects and saved tool data in Supabase. Row Level Security keeps each user's rows private."""
import json
from datetime import datetime, timezone
import pandas as pd
import streamlit as st
from core.auth import client, enabled


def project_bar():
    ss = st.session_state
    try:
        plist = client().table("projects").select("id,name").order("created_at").execute().data or []
    except Exception as ex:
        st.error(f"Could not load projects: {ex}")
        ss["project_id"] = None
        return
    if "_select_next" in ss:
        ss["proj_sel"] = ss.pop("_select_next")
    if ss.pop("_clear_new", False):
        ss["newproj"] = ""
    names = {p["name"]: p["id"] for p in plist}
    if names:
        ss["project_id"] = names[st.selectbox("Project", list(names), key="proj_sel")]
    else:
        st.info("Create your first project below.")
        ss["project_id"] = None
    name = st.text_input("New project name", key="newproj")
    if st.button("Create project", key="mkproj") and name.strip():
        try:
            client().table("projects").insert({"name": name.strip()}).execute()
            ss["_select_next"], ss["_clear_new"] = name.strip(), True
            st.rerun()
        except Exception as ex:
            st.error(f"Could not create the project: {ex}")


def save_load(tool, key, df, ver_key=None, date_cols=()):
    """Save or load one table of a tool in the current project. key = session_state name that feeds the editor."""
    ss = st.session_state
    if not enabled():
        return
    ver_key = ver_key or key + "_ver"
    with st.expander("Save or load (current project)"):
        pid = ss.get("project_id")
        if not pid:
            st.info("Create or pick a project in the sidebar first.")
            return
        title = st.text_input("Save as", key=f"{tool}_title")
        if st.button("Save", key=f"{tool}_save"):
            if not title.strip():
                st.warning("Give it a name first.")
            else:
                try:
                    data = json.loads(df.to_json(orient="records", date_format="iso"))
                    client().table("saved_items").upsert(
                        {"project_id": pid, "tool": tool, "title": title.strip(), "data": data,
                         "updated_at": datetime.now(timezone.utc).isoformat()}, on_conflict="project_id,tool,title").execute()
                    st.success("Saved.")
                except Exception as ex:
                    st.error(f"Could not save: {ex}")
        try:
            items = (client().table("saved_items").select("title,updated_at").eq("project_id", pid).eq("tool", tool)
                     .order("updated_at", desc=True).execute().data or [])
        except Exception as ex:
            st.error(f"Could not list saved items: {ex}")
            return
        if not items:
            return
        pick = st.selectbox("Saved versions", [i["title"] for i in items], key=f"{tool}_pick")
        a, b = st.columns(2)
        if a.button("Load", key=f"{tool}_load"):
            row = (client().table("saved_items").select("data").eq("project_id", pid).eq("tool", tool)
                   .eq("title", pick).single().execute().data)
            df2 = pd.DataFrame(row["data"])
            for c in date_cols:
                df2[c] = pd.to_datetime(df2[c]).dt.date
            ss[key] = df2
            ss[ver_key] = ss.get(ver_key, 0) + 1
            st.rerun()
        if b.button("Delete", key=f"{tool}_del"):
            client().table("saved_items").delete().eq("project_id", pid).eq("tool", tool).eq("title", pick).execute()
            st.rerun()
