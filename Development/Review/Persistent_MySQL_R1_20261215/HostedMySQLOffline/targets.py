"""Offline verification of observed synthetic S/T resource identities and trusted helper proof.

Reports are observations, not runtime evidence. A future trusted controller must collect
them over the same peer-bound daemon; caller-supplied JSON is never a live authorization.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
import hashlib
import hmac
import re
from authorization import Hold, need, canonical, json_object, hex64, digest_id, IMAGE_CONFIG, digest

DB="btwn_b4_synthetic"
USER="btwn_b4_test"
UUID=r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
DENIES=frozenset(("ipv4_external","ipv6_external","dns","host","lan","cross_target"))
@dataclass(frozen=True)
class Target:
    role:str
    run_id:str
    container_id:str
    generation:str
    volume:str
    volume_identity:str
    namespace:str
    server_uuid:str
    image_manifest:str
    image_config:str
    helper_id:str
    helper_manifest:str
    helper_config:str

def _shape(t):
    need(type(t) is Target and t.role in ("S","T") and re.fullmatch(r"[1-9][0-9]{0,18}",t.run_id)
         and all(hex64(x) for x in (t.container_id,t.generation,t.volume_identity,t.helper_id))
         and t.helper_id!=t.container_id and t.volume==f"cj-p026-{t.run_id}-{t.role.lower()}"
         and re.fullmatch(r"[1-9][0-9]*:[1-9][0-9]*",t.namespace) and re.fullmatch(UUID,t.server_uuid)
         and all(digest_id(x) for x in (t.image_manifest,t.image_config,t.helper_manifest,t.helper_config))
         and t.image_config==IMAGE_CONFIG,"target identity")

def verify_observed(t,obs,pins):
    """Require normalized observations from a future reviewed controller (not inspect-shaped proof).
    Namespace token is device:inode sampled inside verified container; generation and volume
    identity are digest of actual creation/resource metadata, not names alone.
    """
    try:
        _shape(t)
        need(t.image_manifest==pins["image_manifest"] and t.image_config==pins["image_config"]
             and t.helper_manifest==pins["helper_manifest"] and t.helper_config==pins["helper_config"],
             "image pin mismatch")
        need(set(obs)=={"container_id","generation","volume","volume_identity","namespace","server_uuid","label",
            "image_manifest","image_config","helper_id","helper_manifest","helper_config","helper_namespace",
            "network_mode","published_ports","network_count","mounts","helper_mounts","privileged","helper_privileged",
            "helper_user","helper_socket_mounted","restart_policy","helper_restart_policy","sql_positive","denied",
            "version","engine","charset","db_collation","column_collation","sql_mode","fk","isolation","database","user"},
            "missing/unknown observations")
        for k in ("container_id","generation","volume","volume_identity","namespace","server_uuid","image_manifest",
                  "image_config","helper_id","helper_manifest","helper_config"):
            need(obs[k]==getattr(t,k),"observed identity drift: "+k)
        need(obs["label"]==f"cj.p026.run={t.run_id}:{t.role}" and obs["helper_namespace"]==t.namespace
             and obs["network_mode"]=="none" and obs["published_ports"]=={} and type(obs["network_count"]) is int
             and obs["network_count"]==1 and obs["mounts"]==[{"type":"volume","name":t.volume,"destination":"/var/lib/mysql","rw":True}]
             and obs["helper_mounts"]==[{"type":"source","destination":"/cj-input","rw":False}]
             and obs["privileged"] is False and obs["helper_privileged"] is False and obs["helper_socket_mounted"] is False
             and type(obs["helper_user"]) is int and obs["helper_user"]>0 and obs["restart_policy"]=="no" and obs["helper_restart_policy"]=="no",
             "isolation or ownership mismatch")
        need(obs["sql_positive"] is True and type(obs["denied"]) is dict and set(obs["denied"])==DENIES
             and all(v is True for v in obs["denied"].values()),"isolation evidence incomplete")
        need(re.fullmatch(r"8\.0\.46(?:[-+][A-Za-z0-9.]+)?",obs["version"]) and obs["engine"]=="InnoDB"
             and obs["charset"]=="utf8mb4" and obs["db_collation"]=="utf8mb4_0900_bin" and obs["column_collation"]=="utf8mb4_bin"
             and "STRICT_TRANS_TABLES" in obs["sql_mode"].split(",") and type(obs["fk"]) is int and obs["fk"]==1
             and obs["isolation"]=="READ-COMMITTED" and obs["database"]==DB and obs["user"]==USER,
             "SQL target settings")
        return t
    except (KeyError,TypeError,ValueError,AttributeError):
        raise Hold("malformed target observation") from None

@dataclass(frozen=True)
class VerifiedPair:
    source: Target
    restore: Target
    pins_hash: str
    observation_hash: str

def verify_pair(s,t,s_obs,t_obs,pins,run_id):
    a,b=verify_observed(s,s_obs,pins),verify_observed(t,t_obs,pins)
    need(a.role=="S" and b.role=="T" and a.run_id==b.run_id==run_id,"pair role/run")
    for attr in ("container_id","generation","volume","volume_identity","namespace","server_uuid","helper_id"):
        need(getattr(a,attr)!=getattr(b,attr),"S/T identity reused: "+attr)
    need(len({a.container_id,b.container_id,a.helper_id,b.helper_id})==4,"container/helper alias")
    return VerifiedPair(a,b,digest(canonical(pins)),digest(canonical([s_obs,t_obs])))

class PhaseFence:
    """Controller-local ordering fence, driven only by verified observations.
    Not a cross-run ledger and not a substitute for actual backup/restore evidence.
    """
    def __init__(self,pair):
        need(type(pair) is VerifiedPair,"pair required")
        self.pair=pair
        self.state="READY_0009"
        self.evidence_hash=pair.observation_hash
    def issue(self,target,phase):
        if phase=="0009":
            need(self.state=="READY_0009" and target==self.pair.source,"wrong source phase")
            self.state="0009_ISSUED"
        else:
            need(phase=="0010" and self.state=="RESTORE_VERIFIED" and target==self.pair.restore,
                 "independent restore must precede 0010")
            self.state="0010_ISSUED"
        return self.evidence_hash
    def confirm_restore(self,observed):
        # The future live controller obtains these facts by actual CLI, SQL, artifact and
        # comparison checks. Here validate the evidence relation, never fabricate it.
        need(self.state=="0009_ISSUED" and type(observed) is dict
             and set(observed)=={"source_id","restore_id","source_uuid","restore_uuid","source_revision",
             "restore_revision","backup_sha256","restored_backup_sha256","source_schema_sha256","restore_schema_sha256",
             "source_rows_sha256","restore_rows_sha256","source_triggers_sha256","restore_triggers_sha256",
             "source_consistent","restore_verified","source_unchanged","four_triggers_verified"},"restore evidence shape/order")
        s,t=self.pair.source,self.pair.restore
        need(observed["source_id"]==s.container_id and observed["restore_id"]==t.container_id
             and observed["source_uuid"]==s.server_uuid and observed["restore_uuid"]==t.server_uuid
             and observed["source_revision"]==observed["restore_revision"]=="0009_g01_unlink_lifecycle",
             "restore target/revision")
        for left,right in (("backup_sha256","restored_backup_sha256"),("source_schema_sha256","restore_schema_sha256"),
                           ("source_rows_sha256","restore_rows_sha256"),("source_triggers_sha256","restore_triggers_sha256")):
            need(hex64(observed[left]) and observed[left]==observed[right],"restore mismatch")
        need(all(observed[x] is True for x in ("source_consistent","restore_verified","source_unchanged","four_triggers_verified")),
             "restore evidence missing")
        self.evidence_hash=digest(canonical(observed))
        self.state="RESTORE_VERIFIED"

def make_proof(pair,target,lease,source_sha,backend_sha256,phase,*,now,key,fence):
    """Trusted controller creates one phase/target-bound proof after verify_pair and lease consumption.
    Key is a fresh controller-generated per-helper capability delivered only via the verified private
    helper channel. HMAC gives integrity under that assumption, NOT independent trust in the channel.
    No key generation, printing, filesystem export, or live helper launch here.
    """
    _shape(target)
    need(type(pair) is VerifiedPair and target in (pair.source,pair.restore) and pair.pins_hash==lease["pins_hash"],"target not verified in bound pair")
    need(lease["consumed"] is True and lease["attempt"]==1 and lease["run_id"]==target.run_id
         and lease["issued"]<=now<lease["expires"] and phase in ("0009","0010"),
         "proof scope")
    need(hex64(backend_sha256) and type(source_sha) is str and re.fullmatch(r"[0-9a-f]{40}",source_sha)
         and type(key) is bytes and len(key)==32 and hex64(lease["pins_hash"]) and hex64(lease["grant_hash"]),"proof pins")
    need(type(fence) is PhaseFence and fence.pair==pair,"phase fence identity")
    phase_evidence_hash=fence.issue(target,phase)
    p={"target":asdict(target),"run_id":lease["run_id"],"attempt":1,"grant_hash":lease["grant_hash"],
       "pins_hash":lease["pins_hash"],"source_sha":source_sha,"backend_sha256":backend_sha256,
       "phase":phase,"issued":now,"expires":lease["expires"],"pair_observation_hash":pair.observation_hash,"phase_evidence_hash":phase_evidence_hash}
    return canonical({"payload":p,"mac":hmac.new(key,canonical(p),hashlib.sha256).hexdigest()})

def verify_proof(raw,key,*,target,lease,source_sha,backend_sha256,phase,namespace,now):
    try:
        need(type(raw) is bytes and 0<len(raw)<=8192 and type(key) is bytes and len(key)==32,"proof size")
        o=json_object(raw);need(set(o)=={"payload","mac"} and type(o["payload"]) is dict and hex64(o["mac"]),"proof envelope")
        p=o["payload"]
        need(hmac.compare_digest(o["mac"],hmac.new(key,canonical(p),hashlib.sha256).hexdigest()),"proof integrity")
        _shape(target)
        need(set(p)=={"target","run_id","attempt","grant_hash","pins_hash","source_sha","backend_sha256","phase","issued","expires","pair_observation_hash","phase_evidence_hash"}
             and hex64(p["pair_observation_hash"]) and hex64(p["phase_evidence_hash"]) and p["target"]==asdict(target) and namespace==target.namespace
             and p["run_id"]==lease["run_id"]==target.run_id and type(p["attempt"]) is int and p["attempt"]==1
             and lease["attempt"]==1 and lease["consumed"] is True and p["grant_hash"]==lease["grant_hash"]
             and p["pins_hash"]==lease["pins_hash"] and p["source_sha"]==source_sha and p["backend_sha256"]==backend_sha256
             and p["phase"]==phase and (phase,target.role) in (("0009","S"),("0010","T")) and type(p["issued"]) is int and type(p["expires"]) is int
             and lease["issued"]<=p["issued"]<=now<p["expires"]==lease["expires"],"proof target/phase/expiry")
        return p
    except (KeyError,TypeError,ValueError,AttributeError):
        raise Hold("malformed proof") from None

class HostedSyntheticProof:
    """Non-activated PR105 env.py branch body. No database connection is opened here.
    The connection supplied by a future reviewed helper must already be verified local.
    An instance is single-use even on failure; marker set only AFTER checks and rollback.
    Existing native env.py and original migration files remain unmodified.
    """
    def __init__(self):
        self.used=False
    def verify_and_mark(self,connection,*,raw,key,target,lease,source_sha,backend_sha256,phase,namespace,now):
        need(not self.used,"proof already consumed")
        self.used=True
        try:
            verify_proof(raw,key,target=target,lease=lease,source_sha=source_sha,backend_sha256=backend_sha256,
                         phase=phase,namespace=namespace,now=now)
            u=connection.engine.url
            need(connection.dialect.name=="mysql" and u.drivername=="mysql+pymysql"
                 and u.host=="127.0.0.1" and u.port==3306 and u.database==DB and u.username==USER
                 and dict(u.query)=={"charset":"utf8mb4"} and not connection.info.get("b4_3b2_synthetic"),
                 "wrong SQL target or pre-set marker")
            # 0009's original local URL / marker check is kept. Check actual session identity first.
            v,db,coll,mode,fk,uuid,isolation,current_user=connection.exec_driver_sql(
                "SELECT VERSION(),DATABASE(),@@collation_database,@@sql_mode,@@foreign_key_checks,"
                "@@server_uuid,@@transaction_isolation,CURRENT_USER()").one()
            need(re.fullmatch(r"8\.0\.46(?:[-+][A-Za-z0-9.]+)?",v) and db==DB and coll=="utf8mb4_0900_bin"
                 and "STRICT_TRANS_TABLES" in mode.split(",") and type(fk) is int and fk==1
                 and uuid==target.server_uuid and isolation=="READ-COMMITTED"
                 and current_user==USER+"@localhost","SQL session identity or settings")
            # Never stamp or call the migration upgrade function directly.
            connection.rollback()
            connection.info["b4_3b2_synthetic"]=True
        except (KeyError,TypeError,ValueError,AttributeError):
            raise Hold("malformed SQL session or proof") from None

def activate_live(*args,**kwargs):
    raise Hold("OFFLINE CANDIDATE ONLY; trusted controller/helper launch and CLI wiring NOT IMPLEMENTED")

def project_engine_target(*,role,run_id,daemon_generation,db,helper,volume,db_image,helper_image,probe):
    """Project actual Engine inspect-shaped inputs and separately collected namespace/SQL/network facts.
    All input collection remains non-activated. No API/SQL call here. Projection does not confer trust
    to a caller-supplied probe; actual collector must bind probes to full container/helper identities.
    """
    try:
        need(role in ("S","T") and re.fullmatch(r"[1-9][0-9]{0,18}",run_id) and hex64(daemon_generation),"projection scope")
        label=f"{run_id}:{role}"; vol=f"cj-p026-{run_id}-{role.lower()}"
        i,j=db["Id"],helper["Id"];need(hex64(i) and hex64(j) and i!=j,"inspect IDs")
        dh,hh=db["HostConfig"],helper["HostConfig"]
        need(db["Config"]["Labels"]["cj.p026.run"]==label and helper["Config"]["Labels"]["cj.p026.run"]==label
             and db["State"]["Running"] is True and helper["State"]["Running"] is True
             and dh["NetworkMode"]=="none" and hh["NetworkMode"]=="container:"+i
             and dh["Privileged"] is False and hh["Privileged"] is False
             and dh["PublishAllPorts"] is False and hh["PublishAllPorts"] is False
             and not dh["PortBindings"] and not hh["PortBindings"]
             and all(v is None for v in db["NetworkSettings"]["Ports"].values())
             and not hh.get("Binds") and not dh.get("Binds")
             and not any(x.get("Type")=="bind" for x in helper["Mounts"]+db["Mounts"]),"inspect isolation/ownership")
        need(db["Image"]==db_image["Id"] and helper["Image"]==helper_image["Id"]
             and db_image["Os"]==helper_image["Os"]=="linux" and db_image["Architecture"]==helper_image["Architecture"]=="amd64",
             "inspect image/platform")
        need(volume["Name"]==vol and volume["Driver"]=="local" and volume["Scope"]=="local"
             and volume["Labels"]["cj.p026.run"]==label and not volume["Options"]
             and type(volume["CreatedAt"]) is str and volume["CreatedAt"],"volume identity")
        need(len(db["Mounts"])==1 and len(helper["Mounts"])==1,"mount inventory")
        dm,hm=db["Mounts"][0],helper["Mounts"][0]
        need(dm["Type"]=="volume" and dm["Name"]==vol and dm["Destination"]=="/var/lib/mysql" and dm["RW"] is True
             and hm["Type"]=="volume" and hm["Name"]==f"cj-p026-{run_id}-source" and hm["Destination"]=="/cj-input" and hm["RW"] is False,
             "mount identity")
        need(set(db["NetworkSettings"]["Networks"])=={"none"} and not helper["NetworkSettings"]["Networks"]
             and dh["RestartPolicy"]["Name"]==hh["RestartPolicy"]["Name"]=="no","network/restart inventory")
        need(probe["container_id"]==i and probe["helper_id"]==j and probe["engine_generation"]==daemon_generation
             and type(probe["helper_user"]) is int and probe["helper_user"]>0
             and str(probe["helper_user"])==helper["Config"]["User"],"probe binding")
        for row in (db,helper):
            need(type(row["Created"]) is str and row["Created"] and type(row["State"]["StartedAt"]) is str
                 and row["State"]["StartedAt"],"creation generation")
        generation=digest(canonical([daemon_generation,i,db["Created"],db["State"]["StartedAt"]]))
        volume_identity=digest(canonical([daemon_generation,vol,volume["Driver"],volume["CreatedAt"],volume["Labels"]]))
        t=Target(role,run_id,i,generation,vol,volume_identity,probe["namespace"],probe["server_uuid"],
                 probe["image_manifest"],db["Image"],j,probe["helper_manifest"],helper["Image"])
        fields={k:getattr(t,k) for k in ("container_id","generation","volume","volume_identity","namespace","server_uuid",
                "image_manifest","image_config","helper_id","helper_manifest","helper_config")}
        observed={**fields,"label":"cj.p026.run="+label,"helper_namespace":probe["helper_namespace"],
                  "network_mode":"none","published_ports":{},"network_count":1,
                  "mounts":[{"type":"volume","name":vol,"destination":"/var/lib/mysql","rw":True}],
                  "helper_mounts":[{"type":"source","destination":"/cj-input","rw":False}],
                  "privileged":False,"helper_privileged":False,"helper_user":probe["helper_user"],
                  "helper_socket_mounted":False,"restart_policy":"no","helper_restart_policy":"no"}
        for k in ("sql_positive","denied","version","engine","charset","db_collation","column_collation","sql_mode","fk",
                  "isolation","database","user"):
            observed[k]=probe[k]
        return t,observed
    except (KeyError,TypeError,ValueError,AttributeError):
        raise Hold("malformed inspect or probe evidence") from None
