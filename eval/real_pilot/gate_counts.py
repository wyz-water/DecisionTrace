"""Read only the candidate queue of an explicitly selected local pilot project.

Use a dedicated project/discussion per participant and condition. This script
does not create, edit, confirm or reject candidates or export their text.
"""
import argparse
from pathlib import Path
import json
import sys
from urllib.parse import urlencode
from urllib.request import urlopen
from pilot import require, ratio, now, put_json


def summarize(candidates):
    reviewed=[r for r in candidates if r.get("status") in ("CONFIRMED","REJECTED")]
    confirmed=[r for r in reviewed if r["status"]=="CONFIRMED"]
    rejected=len(reviewed)-len(confirmed)
    comparable=[r for r in confirmed if isinstance(r.get("original_payload"),dict) and isinstance(r.get("payload"),dict)]
    edited=sum(r["original_payload"]!=r["payload"] for r in comparable)
    return {"total_candidates":len(candidates),"pending_or_other":len(candidates)-len(reviewed),
            "candidates_reviewed":len(reviewed),"confirmed":len(confirmed),"rejected":rejected,
            "confirmed_with_original":len(comparable),"edited":edited,
            "confirmation_rate":ratio(len(confirmed),len(reviewed)),
            "rejection_rate":ratio(rejected,len(reviewed)),"edit_rate":ratio(edited,len(comparable))}


def collect(project_id, discussion_id=None):
    # The only allowed destination is the existing trusted localhost prototype.
    candidates=[];seen=set();offset=0
    while True:
        params={"project_id":project_id,"limit":100,"offset":offset}
        if discussion_id is not None:params["discussion_id"]=discussion_id
        with urlopen("http://127.0.0.1:8000/candidates?"+urlencode(params),timeout=15) as reply:
            page=json.loads(reply.read().decode("utf-8"))
        batch=page["items"]
        require(isinstance(batch,list),"Unexpected candidate response.")
        for row in batch:
            require(row["project_id"]==project_id and
                    (discussion_id is None or row["discussion_id"]==discussion_id),"API scope mismatch.")
            require(row["id"] not in seen,"Queue changed during snapshot; stop editing and rerun.")
            seen.add(row["id"])
        candidates.extend(batch)
        if not page["has_more"]:
            require(len(candidates)==page["total"],"Queue changed during snapshot; stop editing and rerun.")
            break
        require(batch,"Pagination did not advance.")
        offset+=len(batch)
    return dict(summarize(candidates),project_id=project_id,discussion_id=discussion_id,captured_at=now())


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--project-id",required=True,type=int)
    ap.add_argument("--discussion-id",type=int)
    ap.add_argument("--out",type=Path)
    a=ap.parse_args()
    try:
        require(a.project_id>0 and (a.discussion_id is None or a.discussion_id>0),"IDs must be positive.")
        result=collect(a.project_id,a.discussion_id)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        if result["candidates_reviewed"]!=10 or result["pending_or_other"]:
            print("WARNING: this scope is not a completed ten-candidate review session.",file=sys.stderr)
        if a.out:put_json(a.out,result)
    except (ValueError,OSError,KeyError,TypeError) as exc:
        print(f"ERROR: {exc}",file=sys.stderr)
        raise SystemExit(2)
