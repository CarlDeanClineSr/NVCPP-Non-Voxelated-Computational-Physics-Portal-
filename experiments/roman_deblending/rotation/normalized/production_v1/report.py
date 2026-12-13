from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader,simpleSplit
from reportlab.lib.colors import HexColor
import csv
c=Canvas('NVCPP_Production_Report.pdf',pagesize=(612,792))
c.setTitle('NVCPP | What normalized displacement predicts')
navy='#142D40'; blue='#126483';gray='#475969'
def txt(x,y,s,n=11,b=False,color=navy):
 c.setFillColor(HexColor(color));c.setFont('Helvetica-Bold' if b else 'Helvetica',n);c.drawString(x,y,s)
def para(y,s):
 for line in simpleSplit(s,'Helvetica',11,520):
  txt(46,y,line);y-=15
 return y
def page(num,title):
 txt(46,750,'NVCPP     /     SYNTHETIC OPTICS                                      13 DEC 2026      /      PRODUCTION 01',10,True,blue)
 txt(46,705,title,22,True)
 txt(46,27,'NVCPP     /     No telescope observations used',9,False,gray)
 txt(540,27,str(num)+' / 4',9,True,blue)
def table(y,rows,xs,step=22):
 for i,row in enumerate(rows):
  c.setFillColor(HexColor(navy if not i else ('#E9F2F5' if i%2 else '#F7FAFB')))
  c.rect(45,y-6,522,step,fill=1,stroke=0)
  for x,s in zip(xs,row):txt(x,y,str(s),10,i==0,'#FFFFFF' if not i else navy)
  y-=step
def pic(name,y,h):
 c.drawImage('results/'+name+'.png',40,y,width=532,height=h,preserveAspectRatio=True)
page(1,'Movement relative to width helps predict success')
para(672,'A model using movement divided by optical width predicted correct decisions better than comparable models using angle or pixel movement. Equal normalized movement still produced large differences in accuracy. The strongest model retained additional geometry.')
pic('matched',455,175)
txt(46,431,'What happened when the secondary feature moved half a width?',13,True,blue)
table(402,[['Brightness ratio','First frame passed','Correct if passed','Correct overall'],['3 to 1','84.9%','92.2%','78.3%'],['8 to 1','50.0%','61.7%','30.9%'],['12 to 1','26.5%','46.7%','12.4%']],[55,175,315,447])
para(295,'Each row combines 12,960 fixed and sky decisions at R = 0.50. The initial fit was less likely to separate a faint feature. Even after a successful first fit, the repeat exposure was less likely to resolve that feature correctly. These conditional comparisons cover different subsets of fields.')
txt(46,213,'How to read the experiment',13,True,blue)
para(189,'R = 2 r sin(angle / 2) / W. Here r is radial separation in pixels. W is the geometric mean of the major and minor full widths at half maximum. A sky feature rotates around the primary. A ghost stays fixed. A mixed feature splits its light equally between those predictions. Each case uses the hypothetical sky movement to avoid revealing the true label.')
para(103,'The experiment covers synthetic, registered images with stable optics and known rotation. Its limits apply to the specified simulator, classifier and tested grid.')
c.showPage()
page(2,'Prediction on withheld configurations')
para(673,'Brier score measures mean squared probability error. Lower scores are better. Each model predicts whether the classifier will be correct. The two pure classes have equal weight. Mixed cases and zero rotation are excluded from training and scoring.')
scores={r['model']:r for r in csv.DictReader(open('results/models.csv'))}
names={'null':'Training prevalence','A':'Angle','B':'Pixel movement','C':'Normalized movement (R)','D':'Angle + context','E':'Pixel movement + context','F':'R + context','G':'F + log(r/W), log W and angle','direction':'Directional R + context','measured':'Measured R + context','meas_dir':'Measured directional R + context'}
table(600,[['Model','Inputs','Fixed angles','Matched R']]+[[k,v]+[f'{float(scores[k][i]):.6f}' for i in ['fixed','matched']] for k,v in names.items()],[52,123,381,475],19)
para(356,'Context includes primary flux, brightness ratio, read noise and optical profile family. Three folds held out complete combinations of separation, width and profile. Each fit used only positive fixed angles. The matched-R arm was held back entirely.')
txt(46,282,'Both planned prediction comparisons passed',13,True,blue)
para(257,'F minus D was -0.02624 (97.5% interval -0.02664 to -0.02585). F minus E was -0.01101 (-0.01126 to -0.01077). Both paired intervals exclude zero. The 5,000 resamples kept each field together within its block, conditional on the grid and fitted predictions.')
txt(46,177,'Width calibration',13,True,blue)
para(154,'For broader wings, median measured width was 9.14% above injected width and median R was 8.38% lower. For matched circular and elliptical profiles median width bias was within 0.34%. Replacing injected width with calibrated width changed the pooled fixed-angle score from 0.11417 to 0.11436. Directional width showed no aggregate gain here.')
c.showPage()
page(3,'Equal R did not imply equal performance')
para(673,'Each cell compares two levels of one factor, averaging over the other factors and the two pure classes. Positive values favor the first level. The four columns use the same R targets for every geometry.')
pic('contrasts',220,397)
para(191,'Across 56 planned contrasts, 48 simultaneous intervals were entirely outside the five-point tolerance, six were inside and two were unresolved. The 95% simultaneous half-width was 1.14 percentage points. At R = 0.50, the 3:1 versus 12:1 difference was 65.90 points (64.75 to 67.04).')
para(111,'The richer geometry model performed best. Its score alone cannot identify which additional variable caused the improvement. A fresh test should vary one added input at a time and retain the original first-frame eligibility records.')
c.showPage()
page(4,'Controls, abstentions and evidence')
pic('curves',503,178)
para(478,'Binned curves pool different combinations of conditions. A change between bins need not reflect a physical threshold. The original 28-degree result was specific to its earlier test. It was not a cutoff in this run.')
table(410,[['Positive rolls','Correct','Uncertain','Wrong','Total'],['Fixed ghost','76,807','116,672','921','194,400'],['Sky','75,947','116,838','1,615','194,400'],['Mixed','66,663','125,649','2,088','194,400']],[56,193,286,394,484])
para(304,'All 58,320 zero-roll decisions and all 1,200 primary-only controls were uncertain. Of 194,400 positive-roll fixed cases, 23 were called sky and 898 mixed. Both count as false sky signals. Only 10,463 of 19,440 first frames passed the detection gate. Uncertain calls count as failures in the primary analysis.')
txt(46,205,'Reproducibility checks',13,True,blue)
para(181,'All 324 main blocks and 12 control blocks passed checksum and row verification. Recomputed blocks 0, 161 and 323 plus control 5 matched their original bytes. No optimization or calibration failures were recorded. Each field contributes linked decisions. The 641,520 decisions are not independent trials.')
txt(46,88,'Open the analysis code and results on GitHub',11,True,blue)
c.linkURL('https://github.com/CarlDeanClineSr/NVCPP-Non-Voxelated-Computational-Physics-Portal-/tree/roman/deblending-holdout-v1/experiments/roman_deblending/rotation/normalized/production_v1',(46,82,360,102))
c.save()
