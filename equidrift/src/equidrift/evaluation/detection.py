"""Episode matching preserves non-detections and distinguishes alarm from action."""
import numpy as np


def match_alerts(alerts,episodes,horizon,followup):
    # Alerts carry a day and their actually localized groups. Aggregate alerts do
    # not identify a subgroup; report separate global-event coverage elsewhere.
    matched=set();delays=[];false_localized=0;localized=0
    for alert in alerts:
        for group in alert['groups']:
            localized+=1;eligible=[]
            for i,e in enumerate(episodes):
                latest=e['onset']+followup
                if e['next_onset'] is not None:latest=min(latest,e['next_onset']+horizon)
                if e['group']==group and e['onset']+horizon<=alert['day']<latest:
                    eligible.append(i)
            if not eligible:false_localized+=1
            elif not any(i in matched for i in eligible):
                i=eligible[0];matched.add(i);delays.append(alert['day']-episodes[i]['onset'])
    recall=len(matched)/len(episodes) if episodes else None
    return {'group_recall':recall,'missed_group_episodes':len(episodes)-len(matched),
            'detected_group_episodes':len(matched),'truth_group_episodes':len(episodes),
            'localized_alerts':localized,'false_localized_alerts':false_localized,
            'localization_precision':1-false_localized/localized if localized else None,
            'median_delay_detected_only':float(np.median(delays)) if delays else None,
            'detected_by_90_days':sum(x<=90 for x in delays)/len(episodes) if episodes else None,
            'detected_by_150_days':sum(x<=150 for x in delays)/len(episodes) if episodes else None}
