# Computed findings (bundle2, vulnerable test n=955, clusters 410)
- Pool: exemplars drawn from RAW train pool (8148); 119 test queries (73 unique ex) have exemplar from later-excluded train fn (169 comment-gold + 3 too long) -> must disclose.
- Blank CVE: train 700/7806, test 167/1910 (94 vul). Blank-CVE vul subset ret-null +3.19[-2.36,9.09] n94; CVE-bearing -0.12[-1.25,1.06] n861. Blank random-null -1.06[-5.56,3.51].
- Sim filter (vul): <0.90 n944 ret-null +0.21[-0.98,1.47]; <0.85 +0.07[-1.08,1.29]; <0.80 +0.07[-1.10,1.33]; <0.75 n821 +0.16[-1.05,1.48] ret-rand -0.32[-1.58,0.98]; <0.70 n681 +0.24[-1.09,1.73]
- 19 pairs sim>=.90 (11 vul queries); 13 queries all gold lines in exemplar 50-line window (listing in audit1.json)
- Exemplar content (vul queries): ex vulnerable 563; same CWE 82 (51 & vulnerable); shares >=1 gold line 32; mean jaccard 0.019; same CWE across all 1910 = 8.6% (CWE known both 60.4%)
  ex vul: ret-null +0.53[-1.13,2.24] ret-rand +1.36[-0.38,3.16]; ex clean: -0.26[-1.95,1.50] / -1.62[-3.13,0.00]
  sameCWE n82: +2.44[-2.00,6.53]/-0.81; shares gold line n32: ret-null +6.25[-4.17,17.78] ret-rand +13.54[3.70,25.29] (exploratory, unadjusted)
- Projects (all known): Chrome 460/955 (48%), linux 152, Android 44. test projects in train 902; absent 53 (ret-null +2.52[-4.96,9.63]). Chrome ret-null +0.14[-1.47,2.14]; non-Chrome +0.27[-1.40,1.92]
- Year: <=2014 n400 -0.50[-1.92,1.08]; 2015-16 n207 +0.64[-2.24,3.70]; >=2017 n254 -0.13[-2.21,1.92]; train median 2016, test median 2015 (not temporal)
- gold idx>50 in 110 vul queries (query not truncated; exemplar window 50 lines)
- Precision at prevalence (cluster bootstrap, all 1910): null TPR94.7 FPR2.2: p=.5 97.7[96.9,98.5] .1 82.7[77.4,88.1] .05 69.4[61.8,77.7] .01 30.3[23.7,40.1]; retrieved TPR95.1 FPR2.4: .5 97.5[96.7,98.3] .1 81.4[76.3,86.6] .05 67.5[60.4,75.4] .01 28.5[22.6,37.1]
- Excluded test vul: 1007->955 (52 removed: 50 comment-gold, 2 too long)
