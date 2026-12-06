"""Pure P1-D synthetic comparator; never invokes CLI or emits raw snapshots.
Inputs are supplied observations, not proof of independent capture or continuity.
"""
import projection as p
from transport import Blocked, GATES
VERSION='1.1-L3-P1D-R1'
SCOPE='SYNTHETIC_ENDPOINT_COMPARISON_ONLY'
REPRESENTATIONS=('MISSING','NULL','UNKNOWN','EMPTY_STRING','EMPTY_LIST','EMPTY_OBJECT','OBSERVED_UNMAPPED')

def report(status, error=None):
    result={'version':VERSION,'scope':SCOPE,'status':status,'historical_semantics_resolved':0,
            'unverified_gates':list(GATES),'baseline_approved':False,'execution_authorized':False,
            'live_capture':'NOT_EXECUTED','actual_cli_compatibility':'NOT_TESTED','release':'V1_NO_GO',
            'capture_independence':'NOT_VERIFIED','intervening_activity':'NOT_VERIFIED'}
    if error is not None: result['error']=error
    return result

def validate_pair(first,second):
    try: a=p.project(first)
    except (Blocked,ValueError,UnicodeError,TypeError,OverflowError): raise Blocked('FIRST_PROJECTION_REJECTED') from None
    try: b=p.project(second)
    except (Blocked,ValueError,UnicodeError,TypeError,OverflowError): raise Blocked('SECOND_PROJECTION_REJECTED') from None
    return a,b

def compare_normalized(a,b):
    """Internal only: both inputs must originate from validate_pair. No field silently ignored."""
    for key,code in [('scope','SCOPE_DRIFT'),('context','CONTEXT_DRIFT'),('endpoint','ENDPOINT_IDENTITY_DRIFT'),('images','IMAGE_DRIFT'),('volumes','VOLUME_DRIFT'),('networks','NETWORK_DRIFT')]:
        if not p.exact(a[key],b[key]): raise Blocked(code)
    aa,bb=a['containers'],b['containers']
    if len(aa)!=len(bb): raise Blocked('CONTAINER_SET_DRIFT')
    for x,y in zip(aa,bb):
        if not p.exact({k:x[k] for k in ('Id','Name','Image')},{k:y[k] for k in ('Id','Name','Image')}): raise Blocked('CONTAINER_IDENTITY_DRIFT')
        for key,code in [('State','STATE_DRIFT'),('Config','CONFIG_DRIFT'),('Mounts','MOUNT_DRIFT'),('DependencyScriptSHA256','SCRIPT_DRIFT')]:
            if not p.exact(x[key],y[key]): raise Blocked(code)
        if not p.exact(x,y): raise Blocked('CONTAINER_PROJECTION_DRIFT')
    if not p.exact(a,b): raise Blocked('NORMALIZED_PROJECTION_DRIFT')

def historical_pair(first,second):
    """No approved historical mapping: preserve separate representation tags only.
    All ten fields in each observation remain UNKNOWN_HISTORICAL, including equal raw values.
    """
    if first is None and second is None: return {'observations_supplied':0,'unknown_fields':0,'representation_counts':{k:0 for k in REPRESENTATIONS},'historical_comparison':'NOT_SUPPLIED'}
    if first is None or second is None: raise Blocked('HISTORY_PAIR_REQUIRED')
    try: a=p.historical_tags(first);b=p.historical_tags(second)
    except (Blocked,ValueError,UnicodeError,TypeError,OverflowError): raise Blocked('HISTORY_REJECTED') from None
    if not all(v['observation']=='fixture-observation-A' for v in a.values()) or not all(v['observation']=='fixture-observation-B' for v in b.values()): raise Blocked('HISTORY_PROVENANCE_ORDER')
    counts={k:0 for k in REPRESENTATIONS}
    for row in (a,b):
        for v in row.values():
            if v['semantic_status']!='UNKNOWN_HISTORICAL' or v['representation'] not in counts: raise Blocked('HISTORY_TAG_CONTRACT')
            counts[v['representation']]+=1
    return {'observations_supplied':2,'unknown_fields':len(a)+len(b),'representation_counts':counts,'historical_comparison':'UNKNOWN_HISTORICAL'}

def synthetic_known_reference_review(a):
    """Invented known-state examples ONLY, not recovered historical records.
    Fixed old fixtures 3/4 model a temporal change and a match; no real pins inferred.
    """
    byid={r['Id']:r for r in a['containers']}
    refs=((p.IDS[3],'running'),(p.IDS[4],'exited'))
    counts={'MATCH':0,'DIFFERENCE_REVIEW':0}
    for cid,observed in refs:
        counts['MATCH' if byid[cid]['State']['Status']==observed else 'DIFFERENCE_REVIEW']+=1
    return {'scope':'INVENTED_KNOWN_STATE_EXAMPLES_ONLY','counts':counts}

def compare(first,second,history_first=None,history_second=None):
    """Public safe report, no input values, raw exception strings, hashes or IDs."""
    try:
        a,b=validate_pair(first,second)
        compare_normalized(a,b)
        hist=historical_pair(history_first,history_second)
        r=report('SYNTHETIC_ENDPOINT_MATCH_REVIEW_REQUIRED')
        r.update(endpoint_comparison='MATCH',containers=len(a['containers']),images=len(a['images']),volumes=len(a['volumes']),networks=len(a['networks']),old_state_review_count=a['old_state_review_count'],history=hist,synthetic_known_state_review=synthetic_known_reference_review(a))
        return r
    except Blocked as e:
        # Codes generated only by this module or mapped from C, never caller text.
        allowed={'FIRST_PROJECTION_REJECTED','SECOND_PROJECTION_REJECTED','SCOPE_DRIFT','CONTEXT_DRIFT','ENDPOINT_IDENTITY_DRIFT','IMAGE_DRIFT','VOLUME_DRIFT','NETWORK_DRIFT','CONTAINER_SET_DRIFT','CONTAINER_IDENTITY_DRIFT','STATE_DRIFT','CONFIG_DRIFT','MOUNT_DRIFT','SCRIPT_DRIFT','CONTAINER_PROJECTION_DRIFT','NORMALIZED_PROJECTION_DRIFT','HISTORY_PAIR_REQUIRED','HISTORY_REJECTED','HISTORY_PROVENANCE_ORDER','HISTORY_TAG_CONTRACT'}
        return report('BLOCKED',str(e) if str(e) in allowed else 'COMPARISON_REJECTED')
    except (ValueError,UnicodeError,TypeError,OverflowError,KeyError,IndexError):
        return report('BLOCKED','COMPARISON_REJECTED')
