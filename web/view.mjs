export function summarize(c){
 const e=c.event;
 const max=Math.max(c.baseline.p95,...c.history.map(row=>row.p95),1);
 const bars=c.history.map(row=>({h:120*row.p95/max,ms:row.p95.toFixed(1),minute:row.minute}));
 return {bars,baseline:135-120*c.baseline.p95/max,
   facts:[['Requests',e.requests],['p95 latency',e.p95.toFixed(0)+' ms'],
          ['Error rate',(100*e.error_rate).toFixed(1)+'%'],['Score',e.score.toFixed(3)]],
   summary:c.signals.length?
     'Review '+c.signals.join(' and ')+'. Latency is '+c.delta.latency_ratio.toFixed(2)+'× baseline. Error rate changed by '+c.delta.error_pp.toFixed(1)+' percentage points.':
     'No signal crossed the review thresholds. The anomaly score alone cannot identify a cause.'};
}
