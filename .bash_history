
python - << 'PY'
import oracledb, os
USER="ADMIN"; PWD="NewHeights@2025"
W="/home/opc/wallet"; H="adb.af-johannesburg-1.oraclecloud.com"
S="gd8f43e419a0d0f_demo2o25_tp.adb.oraclecloud.com"
DSN=f"tcps://{H}:1522/{S}?wallet_location={W}&retry_count=20&retry_delay=3&ssl_server_dn_match=true"

with oracledb.connect(user=USER, password=PWD, dsn=DSN, wallet_password=PWD) as conn:
    cur = conn.cursor()
    try:
        cur.execute("TRUNCATE TABLE EVENTSENTIMENTANALYSIS")
        conn.commit()
        cur.execute("SELECT COUNT(*) FROM EVENTSENTIMENTANALYSIS")
        print("✅ EVENTSENTIMENTANALYSIS truncated successfully.")
        print("Row count after truncate:", cur.fetchone()[0])
    except oracledb.Error as e:
        print("⚠️ Error:", e)
PY

ls
cd app/
ls 
vi app_oracle.py
source ~/oracledemo/bin/activate
nohup python app_oracle.py > flask.log 2>&1 &
ls
cd ..
ls
cd app/
ls
pkill -f app_event.py
cd app/
nohup python app_oracle.py > flask.log 2>&1 &
pkill -f app_oracle.py
vi app_oracle.py 
nohup python app_oracle.py > flask.log 2>&1 &
python - << 'PY'
import oracledb
USER="ADMIN"; PWD="NewHeights@2025"
W="/home/opc/wallet"; H="adb.af-johannesburg-1.oraclecloud.com"
S="gd8f43e419a0d0f_demo2o25_tp.adb.oraclecloud.com"
DSN=f"tcps://{H}:1522/{S}?wallet_location={W}&retry_count=20&retry_delay=3&ssl_server_dn_match=true"

with oracledb.connect(user=USER, password=PWD, dsn=DSN, wallet_password=PWD) as c:
    cur=c.cursor()
    # Disable FK → TRUNCATE child → TRUNCATE parent → Re-enable FK
    cur.execute("ALTER TABLE event_feedback_topic_scores DISABLE CONSTRAINT fk_feedback")
    cur.execute("TRUNCATE TABLE event_feedback_topic_scores")
    cur.execute("TRUNCATE TABLE event_feedback")
    cur.execute("ALTER TABLE event_feedback_topic_scores ENABLE CONSTRAINT fk_feedback")
    c.commit()
    # Show counts
    for t in ["event_feedback", "event_feedback_topic_scores"]:
        cur.execute(f"SELECT COUNT(*) FROM {t}")
        print(f"{t} rows:", cur.fetchone()[0])
PY

event_feedback rows: 0
event_feedback_topic_scores rows: 0
[opc@mrudemo2025 ~]$ python - << 'PY'
import oracledb, os
USER="ADMIN"; PWD="NewHeights@2025"
W="/home/opc/wallet"; H="adb.af-johannesburg-1.oraclecloud.com"
S="gd8f43e419a0d0f_demo2o25_tp.adb.oraclecloud.com"
DSN=f"tcps://{H}:1522/{S}?wallet_location={W}&retry_count=20&retry_delay=3&ssl_server_dn_match=true"

with oracledb.connect(user=USER, password=PWD, dsn=DSN, wallet_password=PWD) as conn:
    cur = conn.cursor()
    try:
        cur.execute("TRUNCATE TABLE EVENTSENTIMENTANALYSIS")
        conn.commit()
        cur.execute("SELECT COUNT(*) FROM EVENTSENTIMENTANALYSIS")
        print("✅ EVENTSENTIMENTANALYSIS truncated successfully.")
        print("Row count after truncate:", cur.fetchone()[0])
    except oracledb.Error as e:
        print("⚠️ Error:", e)
PY

clear
ls
cd app/
ls
vi clear_event_data.py
clear

python ~/clear_event_data.py
ls
python clear_event_data.py 
clear
ls
vi app_oracle.py 
kill -9 $(ps -ef | grep app_oracle | grep python | awk '{print $2}')
cd ~/app
source ~/oracledemo/bin/activate
nohup python app_oracle.py > flask.log 2>&1 &
ls
python3 -m venv vector_env
ls
source vector_env/bin/activate
pip install streamlit openai oracledb pypdf
vi vector.py
clear
streamlit run vector.py
rm vector
rm vector.py 
ls
vi vector.py
clear
streamlit run vector.py
clear
ls
cd vector_env/
ls
cd ..
ls
rm vector.py 
cd vector_env/
ls
vi vector.py
streamlit run vector.py
clear
ls
rm vector.py 
vi vector.py
streamlit run vector.py
ls
vi vector2.py
streamlit run vector2.py
ls
vi vector2.py 
streamlit run vector2.py
vi zesco_devices.py
streamlit run zesco_devices.py 
rm zesco_devices.py 
vi zesco_devices.py
streamlit run zesco_devices.py 
vi load_dummy_sites.py
python load_dummy_sites.py 
streamlit run zesco_devices.py 
streamlit run zesco_devices.py
ls
cd vector_
cd vector_env/
python activate vector_env
source bin/activate
ls
streamlit run zesco_devices.py 
ls
cd vector_e
cd vector_env/
source bin/activate
ls
vi zesco_devices_images.py
python zesco_devices_images.py 
streamlit run zesco_devices_images.py
vi zesco_devices_docs.py
streamlit run zesco_devices_docs.py
LS
ls
streamlit vector2.py 
streamlit run vector2.py
streamlit run zesco_devices_images.py
streamlit run vector2.py
ls
vi zesco_loader.py
vi zesco_devices
vi zesco_loader.py
python3 zesco_loader.py
ls
rm zesco_loader.py 
vi zesco_loader.py
python3 zesco_loader.py
vi zesco_spatial_iot.py
streamlit run zesco_spatial_iot.py 
clear
ls
rm zesco_spatial_iot.py 
vi zesco_spatial_iot.py
streamlit run zesco_spatial_iot.py 
clear
ls
rm zesco_spatial_iot.py 
vi zesco_spatial_iot.py
clear
streamlit run zesco_spatial_iot.py 
clear
ls
vi vector
clear
vi vector.py 
clear
ls
rm vector.py 
ls
vi app.py
clear
streamlit run app.py 
clear
vi zesco_graph_py.py
ls
cd vector_env/
ls
cd ..
ls
mv zesco_graph_py.py ~/vector_env/zesco_graph_py.py
ls
cd vector_env/
ls
source bin/activate
streamlit run zesco_graph_py.py
cd /home/opc/vector_env
source bin/activate
nohup streamlit run app.py --server.port 8501 --server.address 0.0.0.0 > streamlit.log 2>&1 &
ls
cd vector_env/
ls
clear
source bin/activate
vi zesco_backfill.py
ls
python zesco_backfill.py
ls
mkdir .oci
]ls
ls -a
cd .oci/
ls
clear
vi oci_api_key.pem
clear
ls
pwd
ls
mkdir config
ls
pwd
mv oci_api_key.pem /home/opc/.oci/
ls
mv oci_api_key.pem /home/opc/.oci/config/
ls
clear
cd config/
ls
pwd
ls
vi config
clear
ls
pwd
ls
pwd
ls
cd ,,
cd ..
ls
cd ..
ls
pwd
cd .oci/
ls
vi config
ls
rm config/
rm -rf config
ls
pwd
vi config
clear
ls
vi oci_api_key.pem
cat oci_api_key.pem 
clear
chmod 600 /home/opc/.oci/oci_api_key.pem
chmod 600 /home/opc/.oci/config
ls
cd ..
ls
source ~/vector_env/bin/activate
ls
vi embed_text_demo.py
python run embed_text_demo.py 
ls
pwd
streamlit run embed_text_demo.py 
vi embed_text_demo.py 
pip install --upgrade oci
clear
streamlit run embed_text_demo.py 
ks
ls
vi embed_text_demo.py 
clear
streamlit run embed_text_demo.py 
vi embed_text_demo.py 
streamlit run embed_text_demo.py 
vi embed_text_demo.py 
streamlit run embed_text_demo.py 
ls
cd vector_env/
ls
streamlit run app.py 
clear
ls
vi vectorchunk.py
clear
streamlite run vectorchunk.py 
streamlit run vectorchunk.py 
pip install PyPDF2
streamlit run vectorchunk.py 
ngrok http 5000
streamlit run vectorchunk.py 
source/activate
ls
cd vector_env/
source venv/bin/activate
ls
source venv/bin/
source venv/bin/activate
source /bin/activate
source vector_env/bin/activate
cd ..
source vector_env/bin/activate
ls
cd vector_
cd vector_env/
ls
python speechdemo.py 
ls
vi vectorchunk.py 
clear
mkdir speech
vi a.py
vi b.py
mv a.py a_config.py
ls
cd speech/
ls
cd ..
ls
mv a_config.py /home/opc/vector_env/speech
ls
cd speech/
ls
vi b_db.py
vi c_ai.py
vi d_app.py
python d_app.py
l
ls
rm c_ai.py 
vi c_ai.py
python d_app.py
rm c_ai.py 
vi c_ai.py
python d_app.py
ls
ls 
cd vector_env/
ls
source bin/activate
rm vectorchunk.py 
vi vectorchunk.py
streamlit run vectorchunk.py 
ls
rm vectorchunk.py 
vi vectorchunk.py
streamlit run vectorchunk.py 
clear
rm vectorchunk.py 
vi vectorchunk.py
clear
streamlit run vectorchunk.py 
rm vectorchunk.py 
vi vectorchunk.py
streamlit run vectorchunk.py 
python -c "import oracledb; print(oracledb.__version__)"
rm vectorchunk.py 
vi vectorchunk.py
streamlit run vectorchunk.py 
clear
rm vectorchunk.py 
vi vectorchunk.py
clear
streamlit run vectorchunk.py 
rm vectorchunk.py 
vi vectorchunk.py
streamlit run vectorchunk.py 
vi vectorchunk.py
streamlit run vectorchunk.py 
vi vectorchunk.py
streamlit run vectorchunk.py 
vi vectorchunk.py
streamlit run vectorchunk.py 
rm vectorchunk.py 
vi vectochunk.py
streamlit run vectorchunk.py 
streamlit run vectochunk.py 
rm vectochunk.py 
vi vectorchunk.py
clear
streamlit run vectorchunk.py 
pip install flask oracledb oci
vi speechdemo.py
python speechdemo.py 
ls
rm speechdemo.py 
vi speechdemo.py
python speechdemo.py 
rm speechdemo.py 
vi speechdemo.py
python speechdemo.py 
rm speechdemo.py 
vi speechdemo.py
clear
python speechdemo.py 
ngrok http 5000
ls
cd vector_env/
ls
cd speech/
ls
rm c_ai.py 
vi c_ai.py
source bin/activate
cd ..
ls
cd ..
ls
source bin/activate
cd /home/opc/vector_env
source bin/activate
python d_app.py
cd speech/
cd /home/opc/vector_env
source bin/activate
python d_app.py
ls
cd speech/
python d_app.py
rm c_ai.py 
vi c_ai.py
clear
python d_app.py
mv c_ai.py c_ai.py.bk
ls
vi c_ai.py
ls
vi c_ai.py
python d_app.py
clear
rm c_ai.py
vi c_ai.py
python d_app.py
rm c_ai.py
vi c_ai.py
clear
python d_app.py
ls
rm c_ai.py
vi c_ai.py
clear
python d_app.py
ls
lear
clear
ls
cd vector_
cd vector_env/
ls
cd speech/
ls
clear
ls
python test_conn_easy.py 
python test.py
cat test.py
clear
ls
python test.py
ls
cd vector_env/
ls
cd speech/
ls
cat c_ai.py
q!
cat a_config.py 
q!
cat b_db.py 
clear
ls
clear
ls
cd vector_env/
source bin/activate
ls
streamlit run app.py
clear
ls
