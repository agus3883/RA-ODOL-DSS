"""Candidate mathematical primitives, NOT trained or approved for operational use."""
import math
from collections import defaultdict
def moments(residuals, groups, lam=10.0, eps=1e-6):
    if len(residuals)!=len(groups) or not residuals or lam<=0 or eps<=0 or not all(math.isfinite(e) for e in residuals):
        raise ValueError("invalid development residuals")
    m=sum(residuals)/len(residuals)
    v=sum((e-m)**2 for e in residuals)/len(residuals)
    buckets=defaultdict(list)
    for e,g in zip(residuals,groups):buckets[g].append(e)
    global_pair=(m,max(eps,math.sqrt(v)))
    pairs={g:((sum(a)+lam*m)/(len(a)+lam),max(eps,math.sqrt((sum((e-m)**2 for e in a)+lam*v)/(len(a)+lam)))) for g,a in buckets.items()}
    return global_pair,pairs
def conformal_q(scores,alpha):
    if not scores or not 0<alpha<1 or any(not math.isfinite(x) or x<0 for x in scores):
        raise ValueError("invalid calibration")
    k=math.ceil((len(scores)+1)*(1-alpha))
    if k>len(scores):return None
    return sorted(scores)[k-1]
def severity(mu,scale,residuals):
    if not residuals or not math.isfinite(mu) or not math.isfinite(scale) or scale<=0 or not all(math.isfinite(e) for e in residuals):raise ValueError("invalid severity inputs")
    return sum(max(0,mu+scale*e) for e in residuals)/len(residuals)
def rank_review(items,K,rho):
    if type(K) is not int or K<0 or not 0<=rho<=1:raise ValueError("invalid budget")
    ids=[x["id"] for x in items]
    if len(set(ids))!=len(ids):raise ValueError("duplicate event")
    for x in items:
        if not isinstance(x["id"],str) or not x["id"] or not all(math.isfinite(x[k]) for k in ("lo","hi","utility")) or x["lo"]>x["hi"] or x["utility"]<0:raise ValueError("invalid scores: manual review required")
    ambiguous=[x for x in items if x["lo"]<=0<=x["hi"]]
    reserved=sorted(ambiguous,key=lambda x:(-x["hi"],x["id"]))[:math.floor(rho*K)]
    used={x["id"] for x in reserved}
    remaining=sorted((x for x in items if x["id"] not in used),key=lambda x:(-x["utility"],x["id"]))[:max(0,K-len(reserved))]
    return [x["id"] for x in reserved+remaining]
