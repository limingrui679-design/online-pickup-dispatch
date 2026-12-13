// Generated from product/validation/extension/results.json by views.py.
export default {
  "title": "Can every city spend the same 20 reviews on better alerts?",
  "answer": "Among 2,212,845 arrivals, each policy used 6,100 reviews. The risk score caught 204 late pickups versus 209 for earliest deadline, with a shorter median wait (20 vs 27 minutes).",
  "metric": "Late orders flagged with 1,220 reviews per city",
  "unit": "",
  "digits": 0,
  "method": "Keep the full September–October arrival stream. At each half-hour close, choose one still-open request from that interval if time remains before its deadline. Compare oldest first, earliest deadline and a frozen risk score on identical slots, with and without the 20-per-day limit.",
  "boundary": "Waiting time is the simulated delay from acceptance to review. The hindsight bound uses future outcomes. Alerts measure identification only. They do not establish prevention.",
  "source": "Cainiao AI · LaDe-P · five original city files",
  "sourceUrl": "https://huggingface.co/datasets/Cainiao-AI/LaDe-P",
  "key": "pickup",
  "tag": "2.21 million orders",
  "teaser": "At 6,100 checks each, the earliest deadline found five more late orders than the risk score.",
  "action": "Compare queues",
  "filter": "Measure",
  "code": "https://github.com/limingrui679-design/online-pickup-dispatch/tree/main/product/validation/extension",
  "views": [
    {
      "name": "Risk hits by city",
      "note": "The same hourly slots are available to all rules. Late means missed pickup deadline. A false alert uses a slot even when the order finishes on time.",
      "rows": [
        [
          "Chongqing",
          48,
          "Oldest 23 · earliest due 37 · median wait 19 min"
        ],
        [
          "Hangzhou",
          40,
          "Oldest 26 · earliest due 48 · median wait 23 min"
        ],
        [
          "Jilin",
          1,
          "Oldest 1 · earliest due 2 · median wait 26 min"
        ],
        [
          "Shanghai",
          81,
          "Oldest 28 · earliest due 112 · median wait 19 min"
        ],
        [
          "Yantai",
          34,
          "Oldest 9 · earliest due 10 · median wait 10 min"
        ]
      ],
      "metric": "Late orders flagged with 1,220 reviews per city",
      "unit": "",
      "digits": 0
    },
    {
      "name": "First 20 · Hits",
      "note": "Each rule made 6,100 reviews. The paired weekly resampling range for risk minus deadline hits is -30 to +21.",
      "rows": [
        [
          "Oldest",
          87,
          "87 hits · 6,013 false alerts · median wait 30 min"
        ],
        [
          "Earliest due",
          209,
          "209 hits · 5,891 false alerts · median wait 27 min"
        ],
        [
          "Risk score",
          204,
          "204 hits · 5,896 false alerts · median wait 20 min"
        ]
      ],
      "metric": "Late orders identified",
      "unit": "",
      "digits": 0
    },
    {
      "name": "First 20 · Wait",
      "note": "Each rule made 6,100 reviews. The paired weekly resampling range for risk minus deadline hits is -30 to +21.",
      "rows": [
        [
          "Oldest",
          30.0,
          "87 hits · 6,013 false alerts · median wait 30 min"
        ],
        [
          "Earliest due",
          27.0,
          "209 hits · 5,891 false alerts · median wait 27 min"
        ],
        [
          "Risk score",
          20.0,
          "204 hits · 5,896 false alerts · median wait 20 min"
        ]
      ],
      "metric": "Median minutes from arrival to review",
      "unit": "",
      "digits": 0
    },
    {
      "name": "All windows · Hits",
      "note": "Each rule made 7,801 reviews. The paired weekly resampling range for risk minus deadline hits is -19 to +40.",
      "rows": [
        [
          "Oldest",
          149,
          "149 hits · 7,652 false alerts · median wait 30 min"
        ],
        [
          "Earliest due",
          275,
          "275 hits · 7,526 false alerts · median wait 26 min"
        ],
        [
          "Risk score",
          284,
          "284 hits · 7,517 false alerts · median wait 20 min"
        ]
      ],
      "metric": "Late orders identified",
      "unit": "",
      "digits": 0
    },
    {
      "name": "All windows · Wait",
      "note": "Each rule made 7,801 reviews. The paired weekly resampling range for risk minus deadline hits is -19 to +40.",
      "rows": [
        [
          "Oldest",
          30.0,
          "149 hits · 7,652 false alerts · median wait 30 min"
        ],
        [
          "Earliest due",
          26.0,
          "275 hits · 7,526 false alerts · median wait 26 min"
        ],
        [
          "Risk score",
          20.0,
          "284 hits · 7,517 false alerts · median wait 20 min"
        ]
      ],
      "metric": "Median minutes from arrival to review",
      "unit": "",
      "digits": 0
    },
    {
      "name": "Chongqing · first 20",
      "note": "392,147 accepted orders. Compare the same 1,220 checks against three different queue orders.",
      "rows": [
        [
          "Oldest",
          23,
          "1197 false alerts · median 30 min"
        ],
        [
          "Earliest due",
          37,
          "1183 false alerts · median 24 min"
        ],
        [
          "Risk score",
          48,
          "1172 false alerts · median 19 min"
        ]
      ],
      "metric": "Late orders identified",
      "unit": "",
      "digits": 0
    },
    {
      "name": "Hangzhou · first 20",
      "note": "761,016 accepted orders. Compare the same 1,220 checks against three different queue orders.",
      "rows": [
        [
          "Oldest",
          26,
          "1194 false alerts · median 30 min"
        ],
        [
          "Earliest due",
          48,
          "1172 false alerts · median 24 min"
        ],
        [
          "Risk score",
          40,
          "1180 false alerts · median 23 min"
        ]
      ],
      "metric": "Late orders identified",
      "unit": "",
      "digits": 0
    },
    {
      "name": "Jilin · first 20",
      "note": "94,968 accepted orders. Compare the same 1,220 checks against three different queue orders.",
      "rows": [
        [
          "Oldest",
          1,
          "1219 false alerts · median 30 min"
        ],
        [
          "Earliest due",
          2,
          "1218 false alerts · median 28 min"
        ],
        [
          "Risk score",
          1,
          "1219 false alerts · median 26 min"
        ]
      ],
      "metric": "Late orders identified",
      "unit": "",
      "digits": 0
    },
    {
      "name": "Shanghai · first 20",
      "note": "579,517 accepted orders. Compare the same 1,220 checks against three different queue orders.",
      "rows": [
        [
          "Oldest",
          28,
          "1192 false alerts · median 30 min"
        ],
        [
          "Earliest due",
          112,
          "1108 false alerts · median 29 min"
        ],
        [
          "Risk score",
          81,
          "1139 false alerts · median 19 min"
        ]
      ],
      "metric": "Late orders identified",
      "unit": "",
      "digits": 0
    },
    {
      "name": "Yantai · first 20",
      "note": "385,197 accepted orders. Compare the same 1,220 checks against three different queue orders.",
      "rows": [
        [
          "Oldest",
          9,
          "1211 false alerts · median 30 min"
        ],
        [
          "Earliest due",
          10,
          "1210 false alerts · median 27 min"
        ],
        [
          "Risk score",
          34,
          "1186 false alerts · median 10 min"
        ]
      ],
      "metric": "Late orders identified",
      "unit": "",
      "digits": 0
    }
  ]
};
