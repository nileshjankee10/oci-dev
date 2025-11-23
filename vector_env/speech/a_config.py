# a_config.py
import os
import oracledb
import oci

from oci.generative_ai_inference import GenerativeAiInferenceClient
from oci.generative_ai_inference import models as gen_models
from oci.ai_speech import AIServiceSpeechClient

# -----------------------------------------------------------
# ADB CONFIG (FROM YOU)
# -----------------------------------------------------------
ADB_USER      = "ADMIN"
ADB_PASSWORD  = "NewHeights@2025"
WALLET_DIR    = os.path.expanduser("/home/opc/wallet")
HOST          = "adb.af-johannesburg-1.oraclecloud.com"
SERVICE_NAME  = "gd8f43e419a0d0f_demo2o25_tp.adb.oraclecloud.com"

DSN = (
    f"tcps://{HOST}:1522/{SERVICE_NAME}"
    f"?wallet_location={WALLET_DIR}"
    f"&retry_count=20&retry_delay=3&ssl_server_dn_match=true"
)

def get_db_conn():
    return oracledb.connect(
        user=ADB_USER,
        password=ADB_PASSWORD,
        dsn=DSN,
        wallet_password=ADB_PASSWORD
    )

# -----------------------------------------------------------
# OCI CONFIG
# -----------------------------------------------------------
OCI_CONFIG = oci.config.from_file()   # ~/.oci/config

# Object Storage
OBJECT_STORAGE_NAMESPACE = "axg4dygrbmkf"
SPEECH_BUCKET_NAME       = "njocidemo"

# Compartment (FROM YOU)
COMPARTMENT_OCID = "ocid1.compartment.oc1..aaaaaaaa3742fylkctrea3xthtyi6dfystgwjqpzcjufdvazaolwhhnfojha"

# -----------------------------------------------------------
# GENERATIVE AI (FRANKFURT – DO NOT CHANGE)
# -----------------------------------------------------------
GENAI_ENDPOINT = "https://inference.generativeai.eu-frankfurt-1.oci.oraclecloud.com"

GEN_MODEL_ID   = "cohere.command-a-03-2025"
EMBED_MODEL_ID = "cohere.embed-english-v3.0"

genai_client = GenerativeAiInferenceClient(
    config=OCI_CONFIG,
    service_endpoint=GENAI_ENDPOINT
)

GenModels = gen_models

# -----------------------------------------------------------
# Speech + Object Storage
# -----------------------------------------------------------
speech_client         = AIServiceSpeechClient(OCI_CONFIG)
object_storage_client = oci.object_storage.ObjectStorageClient(OCI_CONFIG)

