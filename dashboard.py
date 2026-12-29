import os
from datetime import datetime, timezone
import json
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st
from dashboard_data import Monitor, room_csv, filter_events, history_entry

st.set_page_config(page_title="FIM | Campus monitoring",layout="wide")
st.markdown("""<style>.block-container{max-width:1380px;padding-top:3.5rem}
[data-testid="stMetric"]{border:1px solid #8396a533;border-top:3px solid #14a89b;
border-radius:10px;padding:10px 16px;background:#8396a50a}
[data-testid="stMetricValue"]{font-size:1.8rem;font-weight:600}
[data-testid="stHeading"] h1{font-size:2rem;padding:0 0 .3rem}
[data-testid="stHeading"] h3{font-size:1.25rem;padding:.3rem 0}
[data-testid="stVerticalBlock"]{gap:.8rem}
h1,h2,h3{letter-spacing:-.035em}</style>""",unsafe_allow_html=True)


@st.cache_resource
def observer(path):
    return Monitor(json.loads(Path(path).read_text(encoding="utf-8"))).start()


def room_name(pair):
    label = m.room_types[pair]
    if label == "Unspecified":
        label = m.rooms[pair][0]
    return f"Room {pair[1]} · {label}"


def table_row(row, fields):
    result = {}
    for field in fields.split():
        value = row.get(field)
        label = {"changed_at":"Time (UTC)", "timestamp":"Time (UTC)",
                 "device_id":"Device", "last_command":"Command", "active":"Event"}.get(field,field.title())
        if field in ("timestamp","changed_at") and value:
            try:
                value = datetime.fromisoformat(value.replace("Z","+00:00")).astimezone(
                    timezone.utc).strftime("%H:%M:%S")
            except (ValueError, AttributeError):
                value = "—"
        elif field == "active":
            value = "Triggered" if value else "Cleared"
        elif isinstance(value,bool):
            value = "ON" if value else "OFF"
        elif field in ("value","threshold") and isinstance(value,(float,int)):
            reason = row.get("reason","").lower()
            unit = (" min" if "minutes" in reason else
                    {"airsensor":" ppm","thermometer":" °C","equipmentsensor":" °C",
                     "lightsensor":" lx"}.get(row.get("device_type"),""))
            value = f"{value:,.1f}".removesuffix(".0")+unit
        elif field == "reason" and isinstance(value,str):
            value = value.replace("co2","CO₂").replace("CO2","CO₂")
            value = value[:1].upper()+value[1:]
        result[label] = "—" if value is None else value
    return result


config_path = os.getenv("FIM_CONFIG","config.json")
limits = json.loads(Path(config_path).read_text(encoding="utf-8"))["thresholds"]
m = observer(config_path)
st.caption("FIM   /   TECHNICAL FACULTIES CAMPUS")
st.title("Campus monitoring")
sections = ["Building overview","Room & controls","Alerts & automation"]
page = st.radio("View", sections, horizontal=True, label_visibility="collapsed")
if page == sections[1]:
    pair = st.selectbox("Floor and room",list(m.rooms),
        format_func=lambda p:f"Floor {p[0]}  /  {room_name(p)}")
    floor,room = pair


@st.fragment(run_every=1)
def render():
    status,data,history,alerts,actions,events,errors = m.snapshot()
    live = [k for k in m.rooms if status[k]=="OK"]
    offline = [k for k in m.devices if status[k]=="OFFLINE"]
    active = [k for k in m.devices if status[k]=="OK" and data[k].get("value") is True]
    st.caption(("🟢 MQTT connected" if m.online else "🔴 Broker disconnected") +
               f"   ·   {len(live)}/{len(m.rooms)} rooms reporting   ·   " +
               ("Simulation "+data[live[0]]["sim_time"] if live else "Waiting for simulator"))
    if not m.online:
        st.warning("MQTT disconnected. Check the broker. Controls are disabled.")
    elif not live:
        st.info("Waiting for room data. Run `python main.py normal` in a separate terminal.")
    elif len(live)<len(m.rooms):
        st.warning("Totals only include rooms with fresh data. Start python main.py in another terminal.")
    cols = st.columns(5)
    cols[0].metric("People",sum(data[k]["occupancy"] for k in live) if live else "—")
    cols[1].metric("Simulated power",f'{sum(data[k]["power_w"] for k in live):,} W' if live else "—")
    cols[2].metric("Devices on",len(active) if live else "—")
    cols[3].metric("Active alerts",len(alerts))
    cols[4].metric("Offline",len(offline))
    if errors:
        st.error("Malformed message on " + ", ".join(errors))
    issues = [f"{k} · {status[k]}" for k in m.devices if status[k] in ("INVALID","FAULT","OFFLINE")]
    if issues:
        with st.expander(f"Device status details ({len(issues)})"):
            st.write("   /   ".join(issues))
    if page == sections[0]:
        for col,f in zip(st.columns(len(set(p[0] for p in m.rooms))),sorted(set(p[0] for p in m.rooms))):
            with col:
                st.subheader(f"Floor {f}")
                for p,(name,capacity) in m.rooms.items():
                    if p[0]!=f:
                        continue
                    with st.container(border=True):
                        st.markdown(f"**{room_name(p)}**")
                        for alert in alerts:
                            if (alert["floor"],alert["room"]) == p:
                                st.badge(f'{alert["device_id"]} · {alert["reason"]}',
                                         color="red" if alert["severity"]=="CRITICAL" else "orange")
                        if p in live:
                            d=data[p]
                            st.write(f'{d["occupancy"]}/{capacity} people  ·  {d["power_w"]} W')
                            st.progress(d["occupancy"]/capacity)
                            st.caption(("Occupied" if d["occupancy"] else "Empty")+"  ·  On: "+
                                (", ".join(k for k in active if m.devices[k][:2]==p) or "—"))
                        else:
                            st.caption(status[p])
    elif page == sections[1]:
        name,capacity=m.rooms[pair]
        st.subheader(f"Room {room}")
        st.caption(f"Room type · {m.room_types[pair]}   |   Capacity · {capacity} people")
        if pair in live:
            d=data[pair]
            st.write(f'{d["occupancy"]}/{capacity} people · {d["power_w"]} W · '+
                     ("Occupied" if d["occupancy"] else "Empty"))
        else:
            st.caption(f"Room status · {status[pair]}")
        devices=[k for k,v in m.devices.items() if v[:2]==pair]
        sensors=[k for k in devices if m.devices[k][3]=="telemetry"]
        actuators = [k for k in devices if k not in sensors]
        if actuators:
            st.subheader("Device controls")
            st.caption("Select MANUAL to enable ON and OFF. Each card shows the last confirmed state.")
        names = {"smartlight":"Light", "ventilationfan":"Ventilation fan",
                 "equipmentswitch":"Equipment switch", "heaters":"Heating",
                 "window":"Window", "projector":"Projector"}
        for i,k in enumerate(actuators):
            if i % 2 == 0:
                cards = st.columns(min(2, len(actuators)))
            d = data.get(k, {})
            valid = m.online and status[k] == "OK"
            mode = d.get("mode", "—") if valid else "—"
            kind = m.devices[k][2]
            with cards[i % 2].container(border=True):
                title, state = st.columns([3, 2])
                title.markdown(f"**{names.get(kind, kind.title())}** · {k}")
                if valid:
                    value = "ON" if d["value"] else "OFF"
                    color = "green" if d["value"] else "gray"
                    badge = "blue" if mode == "AUTO" else "orange"
                    state.markdown(f":{badge}-badge[{mode}] :{color}-badge[{value}]")
                else:
                    state.badge(status[k] if m.online else "Disconnected", color="red")
                for col,(label,cmd,value) in zip(st.columns([2,1,1], gap="small"),[
                    ("Switch to MANUAL" if mode=="AUTO" else "Switch to AUTO" if valid else "Mode","SET_MODE","MANUAL" if mode=="AUTO" else "AUTO"),
                    ("ON","SET",True),("OFF","SET",False)]):
                    if col.button(label,width="stretch",key=f"{k}-{label}",disabled=not valid or (cmd=="SET" and mode!="MANUAL")):
                        try:
                            m.send(k,cmd,value)
                            st.toast(f"{k} · request sent")
                        except ConnectionError as exc:
                            st.error(str(exc))
                reason = table_row(d, "reason")["Reason"]
                st.caption(f'Last command · {d.get("last_command") or "—"} · {reason}')
        heading, export = st.columns([3, 2])
        heading.subheader("Sensor history")
        samples = sum(len(history.get(k, ())) for k in sensors)
        export.download_button(
            "Download room CSV", data=room_csv(pair, m.devices, history),
            file_name=f"floor_{floor}_room_{room}_measurements.csv",
            mime="text/csv", key=f"csv_{floor}_{room}", on_click="ignore",
            disabled=not samples, width="stretch",
        )
        st.caption(f"{samples} readings · Up to 100 valid measurements per sensor · UTC")
        labels={"thermometer":"Temperature","lightsensor":"Light","airsensor":"CO₂",
                "occupancysensor":"Occupancy","equipmentsensor":"Equipment temperature"}
        for i,k in enumerate(sensors):
            if i%2==0:
                cols=st.columns(2)
            with cols[i%2]:
                d=data.get(k,{})
                unit = "°C" if d.get("unit")=="C" else d.get("unit","")
                precision = 0 if unit in ("people","lux") else 1
                value=f'{d["value"]:.{precision}f} {unit}' if status[k]=="OK" else status[k]
                st.markdown(f'**{labels.get(m.devices[k][2],k)} · {k}**　{value}')
                if history.get(k):
                    x,y,_=zip(*history[k])
                    fig=go.Figure(go.Scatter(x=x,y=y,mode="lines+markers",line_color="#09988a",marker_size=4))
                    threshold = {"airsensor":"co2_high","equipmentsensor":"equipment_max"}.get(m.devices[k][2])
                    if threshold:
                        limit = limits[threshold]
                        fig.add_hline(y=limit,line_dash="dash",line_color="#ee9f33",
                                      annotation_text=f"{limit} {unit}",annotation_position="top left")
                    fig.update_layout(height=210,margin=dict(t=20,l=5,b=5,r=10),
                                      xaxis_tickformat="%H:%M:%S",yaxis_title=unit)
                    st.plotly_chart(fig,key="chart_"+k,config={"displayModeBar":False})

    else:
        for title,rows,fields in [
            ("Active alerts",alerts,"severity floor room device_id reason value threshold timestamp"),
            ("Recent automatic actions",[d for d in actions if d["source"]=="automation"],
             "changed_at floor room device_id last_command value reason")]:
            st.subheader(title)
            if rows:
                st.dataframe([table_row(d,fields) for d in rows],hide_index=True)
            else:
                st.caption("No entries yet.")

        st.subheader("Alert history")
        st.caption("Filters apply only to the last 100 events. Active alerts above cover all rooms.")
        rooms, levels, changes = st.columns([2, 1, 1])
        locations = {"All rooms": None}
        locations.update({f"Floor {p[0]} / {room_name(p)}": p for p in m.rooms})
        scope = rooms.selectbox("Floor and room", list(locations), key="history_room")
        level = levels.selectbox("Severity", ["All levels", "WARNING", "CRITICAL"],
                                 key="history_level")
        transitions = {"All events": None, "Triggered": True, "Cleared": False}
        change = changes.selectbox("Event", list(transitions), key="history_event")
        matching = filter_events(events, locations[scope],
                                 None if level == "All levels" else level, transitions[change])
        st.caption(f"Showing {len(matching)} of {len(events)} events · newest first")
        if matching:
            fields = "timestamp active severity floor room device_id reason value threshold"
            st.caption("Cleared · The simulator sends no recovery measurement. A dash marks the missing value.")
            st.dataframe([table_row(history_entry(event), fields) for event in matching], hide_index=True)
        elif events:
            st.info("No events match these filters.")
        else:
            st.caption("No alert events recorded yet.")


render()
