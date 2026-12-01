"""Rerun mid-horizon + geom-gate with correct step units (b_dist / meters)."""
import json, os
import cv2  # noqa: F401
import numpy as np
import torch
from adaptive_blend import angle_between_deg, blend_suppress
from analyze_wp_hard120 import path_kinematics
from eval_by_distance import load_config, load_paired_frames
from eval_d_direct import E_CHECKPOINT, unit
from eval_frame_sets import PAIRED_FRAMES, SPREAD_NPZ, frame_sets
from eval_goal_head import make_split_dataset, meters_per_unit
from eval_position_noise import boot_mean, load_model, subset_index
from eval_testtime import DINO_TEST_PREDICTIONS, rollout
from eval_waypoint_head import blend, head_predict
from revalidate import CACHE_ROOT
from train_e_dino import load_dino_head, read_tokens
import pickle

TURNHARD = "logs/nomad_d/nomad_dino_wp_hist_ctx2_turnhard_2026_10_26_10_04_05"
ABL = os.path.join(TURNHARD, "eval_blend_ablation", "ablation_per_frame.npz")
WP = os.path.join(TURNHARD, "eval_waypoint", "locked_per_frame.npz")
ATTR = "logs/revalidation/wp_oracle_attribution/attribution_per_frame.npz"
MH = "logs/nomad_d/p4_ctx2_multi_horizon_248_2026_10_25_10_25_34"
OUT = "logs/revalidation/ab_autopsy_midhorizon"

def use_cm(m,a): return 100.0*float((m-a).mean())

def main():
    os.makedirs(OUT, exist_ok=True)
    device = torch.device("cuda:0")
    config = load_config("config/nomad_b40.yaml")
    dataset = make_split_dataset(config, "test")
    meters = meters_per_unit(dataset)
    moments = load_paired_frames(PAIRED_FRAMES)
    far = [(n,t,[g[4] for g in goals if g[0]=="20-40"][0]) for n,t,goals in moments]
    sets,_,_ = frame_sets(dataset, moments, meters, SPREAD_NPZ)
    pred=dict(np.load(DINO_TEST_PREDICTIONS)); fm=pred["group"]=="20-40"
    order=np.argsort(pred["frame_index"][fm], kind="stable")
    take=lambda k: pred[k][fm][order]
    gd=take("dino_dir").astype(np.float32); gk=take("dino_kappa").astype(np.float32)
    steps=(take("b_dist")/meters).astype(np.float32)
    # turnhard wp
    c=np.load(WP); wd=c["wp_dir"].astype(np.float32); wk=c["wp_kappa"].astype(np.float32)
    end=c["endpoint"].astype(np.float32)
    attr=np.load(ATTR)
    turn=attr["turn_strict"].astype(bool); hard45=attr["wp_bearing_err_deg"]>=45
    # GT mid horizons
    spacing=int(dataset.waypoint_spacing)
    gtd={2:[],4:[],8:[]}
    wind8=[]; past3=[]; chord=[]
    for name,t,g in far:
        pkl=os.path.join(dataset.data_folder,name,"traj_data.pkl")
        td=pickle.load(open(pkl,"rb"))
        pos=np.asarray(td["position"]); yaw0=float(np.ravel(td["yaw"][t])[0])
        co,si=np.cos(yaw0),np.sin(yaw0); p0=pos[t][:2].astype(np.float64)
        for k in (2,4,8):
            idx=min(t+k*spacing,len(pos)-1)
            d=pos[idx][:2].astype(np.float64)-p0
            local=np.array([co*d[0]+si*d[1], -si*d[0]+co*d[1]])
            nrm=np.linalg.norm(local); local = local/nrm if nrm>1e-6 else np.array([1.,0.])
            gtd[k].append(local.astype(np.float32))
        kin=path_kinematics(td,t,g,spacing,int(dataset.len_traj_pred))
        wind8.append(kin["path_winding_8"]); past3.append(kin["past_winding_3"]); chord.append(kin["chord_arc_ratio"])
    gtd={k:np.stack(v) for k,v in gtd.items()}
    wind8=np.asarray(wind8); past3=np.asarray(past3); chord=np.asarray(chord)
    s=steps[:,None]
    pos={
        "true goal": (take("target")/meters).astype(np.float32),
        "goal head (direct)": (gd*s).astype(np.float32),
        "kappa blend turnhard": (blend(gd,gk,wd,wk)*s).astype(np.float32),
        "true endpoint dir": (unit(end)*s).astype(np.float32),
        "GT d8 only": (gtd[8]*s).astype(np.float32),
        "GT d4 only": (gtd[4]*s).astype(np.float32),
        "GT d2 only": (gtd[2]*s).astype(np.float32),
        "blend GT-d8": (blend(gd,gk,gtd[8],wk)*s).astype(np.float32),
        "blend GT-d4": (blend(gd,gk,gtd[4],wk)*s).astype(np.float32),
        "blend GT-d2": (blend(gd,gk,gtd[2],wk)*s).astype(np.float32),
    }
    # geom oracle: suppress WP when chord_arc high (path curves)
    for lo,hi,lab in ((1.08,1.20,"geom suppress chord"),):
        sup=np.clip((chord-lo)/max(hi-lo,1e-6),0,1).astype(np.float32)
        pos[lab]=(blend_suppress(gd,gk,wd,wk,sup)*s).astype(np.float32)
    # deployable past-winding suppress
    for lo,hi,lab in ((20,50,"deploy suppress pastWind"), (40,80,"deploy suppress wind8")):
        x = past3 if "past" in lab else wind8
        sup=np.clip((x-lo)/max(hi-lo,1e-6),0,1).astype(np.float32)
        pos[lab]=(blend_suppress(gd,gk,wd,wk,sup)*s).astype(np.float32)
    # MH aux
    head,_=load_dino_head(os.path.join(MH,"dino_dir_best.pth"), device)
    from train_goal_dino import load_cache as lc
    cache_path,rows,cmeta=lc(CACHE_ROOT,"test_paired")
    feats=np.load(os.path.join(CACHE_ROOT,"test_paired","features.npy"), mmap_mode="r")
    # try test_paired first (blend ablation style); fallback test
    try:
        d8,k8=head_predict(head,far,rows,feats,device)
    except Exception:
        cache_path,rows,cmeta=lc(CACHE_ROOT,"test")
        feats=np.load(os.path.join(cache_path,"features.npy"), mmap_mode="r")
        d8,k8=head_predict(head,far,rows,feats,device)
    pos["MH d8 blend"]=(blend(gd,gk,d8,k8)*s).astype(np.float32)
    context=max(0,int(head.kind.shape[0])-2)
    with torch.no_grad():
        for start in range(0,len(far),256):
            pass
    # aux predict
    horizons=list(head.aux_horizons)
    dirs={h:[] for h in horizons}; kaps={h:[] for h in horizons}
    with torch.no_grad():
        for start in range(0,len(far),256):
            chunk=far[start:start+256]
            curr=read_tokens(feats,[rows[(c[0],c[1])] for c in chunk]).to(device).float()
            goal=read_tokens(feats,[rows[(c[0],c[2])] for c in chunk]).to(device).float()
            ctx=None
            if context>0:
                past=[read_tokens(feats,[rows[(c[0],c[1]-j)] for c in chunk]).to(device).float() for j in range(1,context+1)]
                ctx=torch.stack(past,1)
            out=head(curr,goal,ctx)
            for i,h in enumerate(horizons):
                dirs[h].append(out[2][i][0].float().cpu().numpy())
                kaps[h].append(out[2][i][1].float().cpu().numpy())
    for h in horizons:
        dh=np.concatenate(dirs[h]); kh=np.concatenate(kaps[h])
        pos[f"MH d{h} blend"]=(blend(gd,gk,dh,kh)*s).astype(np.float32)

    print("rollout...", flush=True)
    model,sched=load_model(load_config("config/nomad_e_oracle.yaml"), E_CHECKPOINT, device)
    am,ade=rollout(model,sched,dataset,far,pos,device,8,8,1,"fix")
    rng=np.random.default_rng(7)
    lines=["=== Corrected locked rollout (steps=b_dist/meters) ===",""]
    subsets=[("all",np.ones(1000,bool)),("turn 0.30m/45deg",sets["turn 0.30m/45deg"]),("B masked spread",sets["B masked spread"]),("hard45",hard45)]
    for sn,mask in subsets:
        idx=np.flatnonzero(mask)
        lines.append(f"[{sn}] n={len(idx)}")
        for name in pos:
            b=boot_mean(am[idx]-ade[name][idx], subset_index(len(idx),1000,rng))
            lines.append(f"  {name:<28} {100*b[0]:+.2f} [{100*b[1]:+.2f}, {100*b[2]:+.2f}]")
        lines.append("")
    # innovation
    def U(name,mask): return use_cm(am[mask], ade[name][mask])
    allm=np.ones(1000,bool); turnm=sets["turn 0.30m/45deg"]
    innov=[
        "=== Innovation (corrected) ===",
        f"kappa turnhard all={U('kappa blend turnhard',allm):+.2f} turn={U('kappa blend turnhard',turnm):+.2f} hard={U('kappa blend turnhard',hard45):+.2f}",
        f"blend GT-d8     all={U('blend GT-d8',allm):+.2f} turn={U('blend GT-d8',turnm):+.2f} hard={U('blend GT-d8',hard45):+.2f}",
        f"blend GT-d4     all={U('blend GT-d4',allm):+.2f} turn={U('blend GT-d4',turnm):+.2f} hard={U('blend GT-d4',hard45):+.2f}",
        f"blend GT-d2     all={U('blend GT-d2',allm):+.2f} turn={U('blend GT-d2',turnm):+.2f} hard={U('blend GT-d2',hard45):+.2f}",
        f"geom suppress   all={U('geom suppress chord',allm):+.2f} turn={U('geom suppress chord',turnm):+.2f} hard={U('geom suppress chord',hard45):+.2f}",
        f"deploy pastWind all={U('deploy suppress pastWind',allm):+.2f} turn={U('deploy suppress pastWind',turnm):+.2f}",
        f"deploy wind8    all={U('deploy suppress wind8',allm):+.2f} turn={U('deploy suppress wind8',turnm):+.2f}",
        f"MH d8 blend     all={U('MH d8 blend',allm):+.2f} turn={U('MH d8 blend',turnm):+.2f}",
        f"MH d4 blend     all={U('MH d4 blend',allm):+.2f} turn={U('MH d4 blend',turnm):+.2f}",
        f"MH d2 blend     all={U('MH d2 blend',allm):+.2f} turn={U('MH d2 blend',turnm):+.2f}",
        f"delta GT-d4 - GT-d8: all {U('blend GT-d4',allm)-U('blend GT-d8',allm):+.2f} turn {U('blend GT-d4',turnm)-U('blend GT-d8',turnm):+.2f}",
        f"delta geom - kappa: all {U('geom suppress chord',allm)-U('kappa blend turnhard',allm):+.2f} hard {U('geom suppress chord',hard45)-U('kappa blend turnhard',hard45):+.2f}",
    ]
    text="\n".join(lines)+"\n"+"\n".join(innov)+"\n"
    print(text)
    open(os.path.join(OUT,"rollout_corrected.txt"),"w",encoding="utf-8").write(text)
    open(os.path.join(OUT,"innovation_corrected.txt"),"w",encoding="utf-8").write("\n".join(innov)+"\n")
    # update summary
    autopsy=open(os.path.join(OUT,"autopsy.txt"),encoding="utf-8").read()
    open(os.path.join(OUT,"summary.txt"),"w",encoding="utf-8").write(autopsy+"\n"+text)
    json.dump({"kappa_all":U('kappa blend turnhard',allm),"gt_d8_turn":U('blend GT-d8',turnm),"gt_d4_turn":U('blend GT-d4',turnm),"geom_hard":U('geom suppress chord',hard45)}, open(os.path.join(OUT,"metrics.json"),"w"), indent=2)
    print("Saved", OUT)

if __name__=="__main__":
    main()
