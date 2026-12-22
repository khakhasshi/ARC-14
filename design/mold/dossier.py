"""A4 shop-review sheets with vector sections/parting contours from tool.json."""
from project import *
from math import cos,sin,atan2
from io import BytesIO
from zipfile import ZipFile,ZIP_DEFLATED
from urllib.parse import quote
from PIL import Image,ImageOps
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

for name,font,index in [('regular','STHeiti Light.ttc',0),('bold','STHeiti Medium.ttc',0),
                        ('num','Avenir Next.ttc',0),('latin','Avenir Next.ttc',5)]:
    pdfmetrics.registerFont(TTFont(name,'/System/Library/Fonts/'+font,subfontIndex=index))

INK='#183342';NAVY='#112E3B';TEAL='#087A78';GRAY='#506974';WHITE='#FFFFFF';PALE='#EAF4F2'
RULE='#C6D7D8';GREY='#F0F5F6';ORANGE='#BB5723';CREAM='#FFF1E3';BLUE='#427CA5'
W,HT=297,210
pdf=canvas.Canvas(str(OUT/(TOOL_NAME+'.pdf')),pagesize=(W*mm,HT*mm),pageCompression=1)
pdf.setTitle('ARC-14  /  A1515 共模座 • 射出模具開發 '+REV)
pdf.setAuthor('JIANGJINGZHE 江景哲')
pdf.setLineJoin(1)


def text(x,y,t,size=10,ink=INK,font='regular',align='left',limit=None):
    t=str(t)
    if limit:
        size=min(size,limit*mm*size/max(.1,pdfmetrics.stringWidth(t,font,size)))
    pdf.setFont(font,size);pdf.setFillColor(HexColor(ink))
    fn={'left':pdf.drawString,'right':pdf.drawRightString,'mid':pdf.drawCentredString}[align]
    fn(x*mm,(HT-y)*mm-.342*size,t)


def paragraph(x,y,w,t,sz=9.6,color=GRAY,leading=5.6):
    for sentence in t.split('\n'):
        s=''
        for ch in sentence:
            if pdfmetrics.stringWidth(s+ch,'regular',sz)>w*mm and ch not in '、。；，）】/':
                text(x,y,s,sz,color);s=''
                y+=leading
            s+=ch
        text(x,y,s,sz,color);y+=leading
    return y


def rect(x,y,w,h,color=GREY,outline=None,rad=0):
    pdf.setFillColor(HexColor(color));pdf.setLineWidth(.45)
    if outline:pdf.setStrokeColor(HexColor(outline))
    pdf.roundRect(x*mm,(HT-y-h)*mm,w*mm,h*mm,rad*mm,fill=1,stroke=bool(outline))


def line(x,y,u,v,color=RULE,th=.5,dash=None):
    pdf.setStrokeColor(HexColor(color));pdf.setLineWidth(th);pdf.setDash(dash or [])
    pdf.line(x*mm,(HT-y)*mm,u*mm,(HT-v)*mm);pdf.setDash([])


def circle(x,y,r,stroke,fill=None,th=.5):
    pdf.setLineWidth(th);pdf.setStrokeColor(HexColor(stroke))
    if fill:pdf.setFillColor(HexColor(fill))
    pdf.circle(x*mm,(HT-y)*mm,r*mm,stroke=1,fill=bool(fill))


def image(name,x,y,w,h):
    path=WORK/(name+'.png')
    pdf.drawImage(str(path),x*mm,(HT-y-h)*mm,w*mm,h*mm,mask='auto',preserveAspectRatio=True,anchor='c')


def heading(x,y,t):text(x,y,t,12,INK,'bold')


def tag(x,y,w,t,bg=PALE,color=TEAL):
    rect(x,y,w,7,bg,rad=1.1);text(x+w/2,y+3.45,t,8.6,color,'bold','mid',w-3)


def header(pg,title,desc):
    pdf.bookmarkPage('sheet'+str(pg));pdf.addOutlineEntry(title,'sheet'+str(pg),0)
    rect(12,9,1.7,11,TEAL)
    text(17,14.5,'ARC-14',18,INK,'num');line(46,10,46,19)
    text(51,14.5,title,16,INK,'bold')
    text(251,14.5,desc,9,GRAY,'regular','right',108)
    tag(257,11,27,f'{pg:02d}   /   {13 if DIRECT else 12}',NAVY,WHITE)
    line(12,25,285,25)
    line(12,195.5,285,195.5)
    text(12,201,f'TW   /   1515-A     •     {REV}     /     {DATE}',8.6,TEAL,'num')
    text(148.5,201,'設計檢討用    •    未發加工',9,ORANGE,'bold','mid')
    text(284,201,'mm    /    依 CAD 座標，勿量取印刷圖',8.4,GRAY,'regular','right')


def table(x,y,widths,rows,rh=8.4,font=9.1,left=(),highlight=(),dark=True):
    for i,values in enumerate(rows):
        bg=(NAVY if dark else TEAL) if not i else (PALE if i in highlight else GREY if i%2 else WHITE)
        rect(x,y+i*rh,sum(widths),rh,bg)
        px=x
        for j,(w,s) in enumerate(zip(widths,values)):
            special=i and j==0
            col=WHITE if not i else TEAL if special else INK
            text(px+(2.05 if j in left else w/2),y+(i+.5)*rh,s,font,col,
                 'bold' if special or not i else 'regular','left' if j in left else 'mid',w-3.25)
            px+=w
    end=y+len(rows)*rh
    line(x,end,x+sum(widths),end)
    return end


def dims(x,y,u,v,t):
    a=atan2(v-y,u-x)
    line(x,y,u,v,TEAL)
    for px,py,s in [(x,y,1),(u,v,-1)]:
        for k in (-1,1):line(px,py,px+1.6*s*cos(a+.31*k),py+1.6*s*sin(a+.31*k),TEAL,.66)
    pdf.saveState();pdf.translate((x+u)*mm/2,(HT-(y+v)/2)*mm)
    pdf.rotate(90 if x==u else 0)
    width=pdfmetrics.stringWidth(str(t),'num',8.5)
    pdf.setFillColor(HexColor(WHITE));pdf.rect(-width/2-3,-5,width+6,10,stroke=0,fill=1)
    pdf.setFillColor(HexColor(TEAL));pdf.setFont('num',8.5);pdf.drawCentredString(0,-2.9,str(t));pdf.restoreState()


def profile(paths,ox,oy,scale,fill,stroke=INK,lw=.45):
    if not paths:return
    p=pdf.beginPath()
    for pts in paths:
        for j,(x,y) in enumerate(pts):
            (p.moveTo if not j else p.lineTo)((ox+x*scale)*mm,(HT-oy+y*scale)*mm)
        p.close()
    pdf.setLineWidth(lw);pdf.setStrokeColor(HexColor(stroke))
    if fill:pdf.setFillColor(HexColor(fill))
    pdf.drawPath(p,stroke=1,fill=bool(fill),fillMode=0)


def cover():
    header(1,'原版頭直裝｜素體射出模具' if DIRECT else '可動人仔｜全套射出模具','一套共用模座    /    六組模仁    /    分批試製')
    rect(12,31,109,143,GREY,rad=2)
    image('open',13,31,107,140)
    tag(17,36,28,'M02  頂出',WHITE,TEAL)
    text(129,37,'A1515',23,INK,'num');text(166,37,'二板冷流道  /  可換模仁',15,TEAL,'bold')
    text(129,48,'自製 11 種、20 件。頭部 1 件自備，直接套入胸身。試配見第 13 頁。' if DIRECT else '12 種零件，21 件一套。每組各打一模，使用同一副模座分批生產。',10,GRAY)
    image('array',125.7,49,162.6,115)
    for j,g in enumerate(GROUPS):
        x=155.2+(j%3)*51.9;y=57.5+(j//3)*52.5
        text(x,y,g['key']+'   '+g['name'],8.6,TEAL,'bold','mid',49)
    tag(130,166,47,'ABS   /   暖白')
    tag(181,166,48,'POM   /   四色')
    tag(233,166,50,'11 件手置入子',CREAM,ORANGE)
    rect(12,178,272,13,NAVY,rad=1.5)
    text(17,184.5,'FreeCAD',11,WHITE,'num');text(42,184.5,f'開啟 {TOOL_NAME}.FCStd   →   選「01 模具控制」   →   資料頁改「組別、檢視」   →   依序按 V、F 適配視圖。',10.1,WHITE)
    pdf.showPage()


def stack():
    header(2,'共用模座與剖面','喬茂精模 1515 大水口 A 型  /  40-40-60')
    image('explode',10,26,78,167)
    text(49,189.3,'M02  分解示意',8.5,GRAY,'bold','mid')
    heading(95,35,'閉模剖面   XZ')
    text(202,35,'切於 Y = +0.50',8.5,GRAY,'regular','right')
    ox,oy,k=148,85,.461
    colors={'TC':'#AAC5CF','A':'#BCD9DF','AI':'#E6F0F1','BI':'#D3E4E7','B':'#85ADBC',
            'BT':'#73929C','SP':'#7F9DA9','EB':'#91B1BA','ET':'#AAC5CF','EP':'#EBBB69','SK':'#D48741','SHOT':'#F6B453'}
    g=GROUPS[1]
    refs={r['code']:r['layer'] for r in DATA['base']+g['records']}
    for code,paths in {**DATA['base_cut'],**g['cut']}.items():
        profile(paths,ox,oy,k,colors.get(refs[code],GREY),INK,.36)
    line(95,oy,200,oy,ORANGE,.6,[4,2]);text(95,oy-2.5,'PL',7.5,ORANGE,'num')
    for x,y in ((202,oy+150*k),(202,oy-60*k)):line(195,y,x+2,y,TEAL)
    dims(202,oy-60*k,202,oy+150*k,'210')
    line(ox-100*k,oy+150*k,ox-100*k,164,TEAL);line(ox+100*k,oy+150*k,ox+100*k,164,TEAL)
    dims(ox-100*k,162,ox+100*k,162,'200')
    table(208,32,[18,39,20],[['代號','層別','厚度'],['TC','上固定板','20'],['A','母模板','40'],['B','公模板','40'],
          ['BT','承板','30'],['SP','間隔塊 ×2','60'],['BC','下固定板','20'],['合計','不含定位環','210'],['ET','上頂板＊','15'],['EB','下頂板＊','15']],8.1,9,highlight=[7])
    text(208,118,'＊頂板位於間隔塊內，不另加總。',8.4,GRAY)
    paragraph(208,128,76,'A、B 板 150×150；上下固定板 200×150。\n導銷 Ø16，偏位角為 (+57, −55)；回位梢 Ø12。',9.4)
    paragraph(208,150,76,'模仁座 84×86、深 17、角 R3.5。各側四支 M6 背鎖，兩支 Ø5 偏位銷。上頂板與頂銷分組更換。',9.4)
    rect(93,173,191,17,PALE,rad=1)
    qty=len(all_rows());base=len(DATA['base'])
    weight=sum(i['volume'] for _,i in all_rows())*7.85e-6
    text(97,178.5,f'共用 {base} 件  +  六組換模件 {qty-base} 件  =  {qty} 件鋼件，估計淨重 {weight:.1f} kg。',10,TEAL,'bold')
    text(97,185,'共用件只計一次。六份 TOOL.step 各是完整裝配狀態，採購時按 BOM 去重。',9.1,INK)
    pdf.showPage()


def dfm():
    header(3,'射出件改版與拔模篩查',f'{BODY_NAME}.FCStd   /   室溫名義尺寸，{PIECES} 件')
    rect(12,31,77,78,GREY,rad=1.2);image('dfm',12,32,51,75);image('rear',55,35,34,67)
    text(50,114,'正面組裝  /  背面分件',8.8,GRAY,'bold','mid')
    heading(12,124,'保留關節中心與積木節距')
    paragraph(12,133,76,'直立裸身高 34.65，頸座高 28.95。頭部外購，落座後總高取決於實物；腳底孔距 8.00。' if DIRECT else '高度 40.20，腳底孔距 8.00。頭殼改為雙向拔模，底部環槽減肉；胸身改為前後分模，背部三處開窗。',9.3)
    paragraph(12,156,76,'頸柱一體成形，短軸讓開，左右兩葉彈性接觸。三處背窗減肉。腰、腕與原試製版配合。' if DIRECT else '頸、腰、腕由環扣改為直孔配開槽摩擦柱，需驗扭矩與保持力。三種橫銷的端面改平。',9.3)
    text(12,185,f'開模版另存為 {BODY_NAME}.FCStd。',8.6,ORANGE,'bold',limit=76)
    rows=[['件號','製品','模組','軸','原 mm³','改 mm³','<1°','主要量測尺寸  /  mm']]
    for n,p in PART.items():
        rows.append([f'{n:02d}',p['title'],p['tool'],REVIEW[n][0],f"{p['src']:.1f}",f"{p['vol']:.1f}",f"{p['draft'][1]:.1f}%",REVIEW[n][1]])
    table(94,31,[12,16,16,11,17,17,16,85],rows,9.8 if DIRECT else 9.05,9.2,left=(7,),highlight=(1,2,5,6))
    paragraph(95,156,187,'「<1°」是近乎平行於開模方向的表面面積占比，含入子面、孔與配合段。這是幾何篩查，不是缺陷率。06 手夾、09 腳掌、03 骨盆優先檢查黏模、擦傷及配合段的修模空間。',9.7)
    paragraph(95,178,187,'外觀面以 1°–2° 作下一輪設計目標；配合孔依功能及拋光另議。先確認背窗、分模痕、頂白與色差限度，再凍結料件。',9.7,TEAL)
    pdf.showPage()


NOTES=[
 ('頭殼正反抽芯、胸腔腰孔由 −Y 退芯。','頭殼環槽及胸背三窗共 5 個越過 PL 的凸芯歸公模。公模仁最高 19.10，備料必須另加餘量。','先確認頭部腰線、背窗及頸柱扭矩；試頭殼凹痕、雙穴保壓與冷卻差。'),
 ('上排上臂、中排大腿、下排腳掌。','橙色為連梢入子。四個球芯隨件離模後另治具退芯；腳掌扣孔朝 −Y 直退。','球窩喉口比芯頭小，先試單穴。三排體積、流長有別，對照短射進度再調分流。'),
 ('上排小腿、下排前臂。','小腿膝踝雙梢共座，前臂腕孔直芯朝 −Y 抽出。兩對穴分別鏡向。','檢查叉耳根部接合線與梢偏擺。腕孔依實際扭矩修正，先量橢圓度。'),
 ('單穴側進膠，分模線通過兩顆髖球。','與手夾同色，單件體積相差約 6.8 倍，分組減少充填失衡；偏載以機台與模板撓度再驗。','檢查球面毛邊及腰柱縫端排氣。側邊進膠不得傷及轉動接面。'),
 ('雙穴鏡向。手夾孔沿主開模方向靠破。','握孔與喉口為功能區。驗 Ø3.18 杆件的夾入／退出力及循環後裂紋。','射出量小，優先核實機台最小計量及滯留時間。增穴後須重排流道與頂針。'),
 ('上排肘銷、中排膝銷、下排踝銷。','單穴銷體積約 12–13 mm³。由帽側進膠，尾槽 0.36 薄鋼應評估獨立可換鑲片。','冷料比最高，需短射核對三排同步充填。比較每組多套復穴及微量射出，再決定量產方案。')]
if DIRECT:
    NOTES[0]=('只射 C02 胸腔。頸柱沿 Y 對開，分模線與頭孔接觸處需控制錯位、毛邊。',
              '取消 C01、左支流道、頂銷 P00/P01。沿用腰芯 C02，三道背窗凸芯歸公模。',
              '單穴偏心，核對偏載。按選定樣頭驗跨寬、落座與轉動阻力；如更改檔位，需重出公母模仁。')


def plan(g):
    ox,oy,k=79,108,1.525
    f=lambda x:ox+k*x
    t=lambda y:oy-k*y
    rect(f(-42),t(43),84*k,86*k,'#F4F8F9','#5A7D89',3.5*k)
    for x in [-35,35]:
        for y in [-35,35]:circle(f(x),t(y),3*k,'#9AAEB6',WHITE)
    for x,y in [(-35,4),(35,-5)]:circle(f(x),t(y),2.5075*k,BLUE,PALE)
    line(f(-44),oy,f(44),oy,'#88A7AD',.44,[4,2]);line(ox,t(-44),ox,t(44),'#88A7AD',.44,[4,2])
    for y in (-14.5,14.5):
        for dy in (-3,3):line(f(-42),t(y+dy),f(42),t(y+dy),'#91BCE0',.46,[3,2])
    for r in g['stations']:
        for x1,y1,x2,y2,w in vent_segments(r):line(f(x1),t(y1),f(x2),t(y2),'#C8A5A7',.60*w)
    profile(g['slips'],ox,oy,k,'#F4BA81',ORANGE,.55)
    profile(g['tree'],ox,oy,k,'#68B5B4',TEAL,.49)
    for r in g['stations']:
        profile(r['xy'],ox,oy,k,'#0C7776',NAVY,.38)
        x,y=r['gate'][:2];circle(f(x),t(y),.51,ORANGE,'#F8AE3B',.35)
    for x,y,d,label in g['pins']:circle(f(x),t(y),d*k/2,'#A33131','#FFE3D3',.55)
    for r in g['stations']:
        side=1 if r['x']>0 else -1
        x,y=r['x'],r['y'];u=x+side*12;v=y+(12 if r['n']<4 else 7.5)
        line(f(x),t(y+1.2),f(u),t(v),INK,.49)
        rect(f(u)-4.45,t(v)-2.33,8.9,4.66,NAVY,rad=.8)
        text(f(u),t(v),r['id'][-3:],7.8,WHITE,'num','mid')
    line(f(-42),t(40),f(-42),34,TEAL);line(f(42),t(40),f(42),34,TEAL)
    dims(f(-42),36,f(42),36,'84')
    line(f(39),t(43),151,t(43),TEAL);line(f(39),t(-43),151,t(-43),TEAL)
    dims(148,t(43),148,t(-43),'86')
    for a,(label,color) in enumerate([('製品',TEAL),('手置芯','#D18747'),('頂銷','#A33131'),('排氣','#C09092'),('水路投影',BLUE)]):
        x=16+a*25.6;circle(x,180.4,1.05,color,color);text(x+2.6,180.4,label,8.1,GRAY)
    text(15,188,'公模俯視   /   PL +0.0005    •    後方孔位以虛線或淡色表示',8.2,GRAY)


def mold(g,j):
    key=g['key'];num=len(g['stations'])
    header(4+j,key+'  /  '+g['name'],f"{g['material']}   •   {g['color']}    /    {num} 穴    /    基板 84 × 86 × 17")
    plan(g)
    heading(158,35,'穴位與側澆口')
    text(284,35,'原點：豎澆道中心  /  PL',8.7,GRAY,'regular','right')
    rows=[['穴','製品','X','Y','澆口 X','寬 × 厚','平段']]
    for r in g['stations']:
        x,y,w,h,ll=r['gate'];rows.append([r['id'][-3:],PART[r['n']]['title'],f"{r['x']:g}",f"{r['y']:g}",
            f'{x:+.3f}',f'{w:.2f} × {h:.2f}',f'{ll:.2f}'])
    end=table(158,41,[14,17,13,13,21,30,18],rows,7.9,9.0)
    d=g['stations'][0]['vent'][3]
    feed=(f"幹 Ø{g['main']:.2f}、" if num>2 else '')+f"支 Ø{g['branch']:.2f}"
    text(158,end+6,'澆口 Y = 穴位 Y   /   '+feed+f'   /   排氣初深 {d:.3f}',8.65,GRAY,limit=125)
    heading(158,end+15,'換模包')
    text(284,end+15,f"手置入子 {sum(r['loose'] for r in g['stations'])}    /    頂銷 {len(g['pins'])}    /    含抓料",8.4,TEAL,'bold','right')
    line(158,end+20,284,end+20)
    for i,s in enumerate(NOTES[j]):
        dy=end+26+i*17.5
        text(158,dy,('PL','SK','T0')[i],9,ORANGE if i==2 else TEAL,'num')
        paragraph(168,dy,116,s,9.25,INK,5.36)
    if num<=2:
        rect(158,141,126,30,GREY,rad=1)
        text(161,147,'局部圖  /  分模面',9.3,TEAL,'bold')
        text(161,155,'原點在主流道中心',8.4,GRAY)
        text(161,163,'橙色為手置芯',8.4,GRAY)
        scale=1.13 if j==0 else 1.93 if j==3 else 2.62
        px=237-((13 if DIRECT else 3) if j==0 else 9 if j==3 else 0)*scale
        profile(g['slips'],px,156,scale,'#F4BA81',ORANGE,.52)
        profile(g['tree'],px,156,scale,'#7DBFBD',TEAL,.49)
        for r in g['stations']:
            profile(r['xy'],px,156,scale,'#0C7776',NAVY,.55)
            x,y=r['gate'][:2];circle(px+x*scale,156-y*scale,.54,ORANGE,'#F8AE3B',.4)
    a=g['resin_mass'];b=g['cold_mass']
    rect(158,176.6,126,13,PALE,rad=1.25)
    text(161,183.1,f"淨件 {a:.3f} g    /    冷料 {b:.3f} g    /    投影 {g['area']:.1f} mm²    /    假設收縮 {100*g['shrink']:.2f}%",9.2,TEAL,'bold',limit=120)
    pdf.showPage()


def check():
    header(10,'脫模順序與干涉篩查','BRep 實體共體積   /   門檻 0.00001 mm³')
    rect(12,31,105,92,GREY,rad=2)
    image('cores',13,21,102,104);tag(16,35,55,'M02  /  料樹與入子示意',WHITE,TEAL)
    heading(12,132,'開模  →  同步頂出  →  模外退芯')
    paragraph(12,141,104,'1   母模相對公模開 84。料樹留公模側；主澆道由 Z 形抓料銷保留。需試模確認實際留模側。',9.5)
    paragraph(12,158,104,'2   頂板推進 12，頂銷同時托住件與手置入子。取出整樹，切澆口後用治具分離入子。',9.5)
    paragraph(12,175,104,'3   確認頂板退回、入子回位及裝向。防呆、扣留、回位檢知與機台保護介面由模廠細化。',9.5)
    heading(126,36,'模內分步檢查')
    rows=[['組別','位置數','精查配對','超限','範圍']]+[[k,m,z,t,'共用件間' if k=='BASE' else '本組內部及與共用件'] for k,m,z,t in counts()]
    table(126,42,[23,25,28,16,66],rows,7.1,9.1)
    paragraph(126,105,157,'合模一次。開距取 0.25、1.5、4、8、27、53、84；全開後頂出取 0.25、1.5、4、8、12。先篩外框再算共體積；分步檢查不涵蓋全行程連續碰撞、彈性或熱變形。',9.25)
    heading(126,127,'模外退芯  /  四個球窩待實證')
    table(126,133,[35,34,40,49],[['穴位','方向','剛體交疊峰值','措施'],
        ['M02 C01–02','向外 ±X',f"{SLIPS['M02C01']['peak']:.3f} mm³",'肩窩彈性退芯'],
        ['M02 C03–04','向外 ±X',f"{SLIPS['M02C03']['peak']:.3f} mm³",'髖窩彈性退芯'],
        ['其餘 7 入子','依穴位','0.000 mm³','抽查未見卡阻']],7.85,9.0)
    rect(126,169,158,21,CREAM,rad=1.4)
    paragraph(129,174.7,152,'球窩口比球芯小，常溫單邊倒扣 0.165。剛性退出不可行；先做單穴試片，量退芯力、裂紋、白化及回彈。若不通過，改喉口、槽長或分瓣芯。',9.45,ORANGE)
    pdf.showPage()


def process():
    header(11,'射出量、冷卻與試模','試算條件   /   平均模內壓 60 MPa   •   係數 1.25')
    rows=[['組別','色別','樹脂','穴數','淨重 g','冷料 g','模次 g','冷料占比','投影 mm²','面積中心 X / Y','鎖模下限 tf']]
    for g in GROUPS:
        a=g['resin_mass'];b=g['cold_mass']
        rows.append([g['key'],g['color'],g['material'],len(g['stations']),f'{a:.3f}',f'{b:.3f}',f'{a+b:.3f}',f'{b/(a+b):.1%}',
                     f"{g['area']:.1f}",f"{round(g['cx'],2) or 0:+.2f} / {g['cy']:+.2f}",f"{g['area']*75/9806.65:.2f}"])
    net,waste=total()
    rows.append(['合計','—','—',PIECES,f'{net:.3f}',f'{waste:.3f}',f'{net+waste:.3f}',f'{waste/(net+waste):.1%}','—','分批','峰值 3.82'])
    table(12,32,[18,20,20,16,23,23,23,27,27,42,33],rows,8.65,9.4,highlight=[7])
    paragraph(12,108,272,'各穴以局部基準放大 1/(1−s)。暫用 ABS：s=0.50%、密度 1.04 g/cm³；POM：s=2.00%、1.41 g/cm³。淨件按常溫體積，冷料按模內體積乘 (1−s)³ 估重。',9.3)
    paragraph(12,116,272,'投影含流道，0.01 mm 網格近似。鎖模力下限 = 面積 × 平均模內壓 × 1.25 / 9806.65。機台選擇更受最小穩定計量、容模厚度、開距及拉桿內距影響。',9.3)
    for x,h,t in [(12,'01   先看微量射出','M05 每模約 0.89 g。M06 冷料占 90.9%。先核料筒滯留，再比較多套復穴或專用微射。家庭模逐排短射查流動平衡。'),
                  (105,'02   四路間接冷卻','A、B 板各設兩路沿 X 的 Ø6 直通水道。Y=±14.5，Z=±27，端部 Ø8.8 深10。接頭與水壓未定；量流量、溫差與漏水。'),
                  (198,'03   試模優先項','M02 先試肩與髖；M06 量尾槽及毛邊。再核 8 mm 腳距、Ø3.18 杆件、頸腰腕扭矩與反覆屈伸。每穴取 5 點作初篩。')]:
        rect(x,125,86,49,GREY,rad=1.4);text(x+4,132,h,11.0,TEAL,'bold');paragraph(x+4,141,77,t,9.5,INK,5.95)
    rect(12,178,272,12,CREAM,rad=1)
    text(16,184,'尚未進行充填、保壓、冷卻及翹曲 CAE。需用選定料號、機台資料與 STEP/SHOT 中的六支料樹逐組驗證。',9.75,ORANGE,'bold')
    pdf.showPage()


def references():
    header(12,'台灣規格對照與待確認資料','點選左欄查閱公開來源  /  '+DATE)
    rows=[['文件','參考依據','查核層級','對應設計項目']]
    for key,name,state,memo,url in SOURCES:
        rows.append([key,name,state,memo])
    table(12,31,[31,84,41,116],rows,10.7,9.35,(1,3))
    for i,(_,_,_,_,url) in enumerate(SOURCES):
        y=31+(i+1)*10.7
        pdf.linkURL(quote(url,safe=':/?&=.-'),(12*mm,(HT-y-10.7)*mm,43*mm,(HT-y)*mm),relative=0)
    paragraph(12,145,272,'CNS 項目只核對國家標準網路服務系統的現行題名、類號及日期；模座尺寸來自供應商公開圖錄。尚需對照標準全文、機台圖與實際模座採購圖。',9.5,ORANGE)
    heading(12,158,'下一版的輸入')
    paragraph(12,167,268,'01   目標批量、月產量、模具壽命、上色方式與是否接受人工入子。\n02   ABS／POM 實際牌號、色母、流向與橫向收縮、外觀紋理、可接受的背部開窗和關節保持力。\n03   射出機廠牌型號與接面圖：最小穩定射出量、螺桿、定位環、噴嘴、拉桿、容模厚度、開距、頂出與水口。',9.8,INK,7.2)
    pdf.showPage()


def neck_sheet():
    header(13,'H1  /  原版人仔頭直裝','自備標準人仔頭    /    02 胸腔一體頸柱    /    無轉接件')
    rect(12,31,92,79,GREY,rad=2)
    image('neck',14,35,88,65)
    text(58,103,'胸身暖白 ABS  /  自由狀態',9.1,TEAL,'bold','mid')
    heading(111,36,'直裝接口  /  尺寸基準')
    table(111,43,[38,46],[['位置','冷件尺寸 mm'],['座面至柱頂','5.70'],['接觸區自由跨寬','5.00'],['短軸 / 槽寬','4.64 / 1.00'],['接觸區距座面','4.45–5.10'],['頂端長軸','4.24'],['座台外徑','6.60']],8.6,9.1)
    heading(203,36,'如何確認鬆緊')
    paragraph(203,46,81,'01  缺口朝左、凹點朝前，按 1 到 6 點順序從小到大試。遇到明顯阻力先退回，避免硬壓。',9.45)
    paragraph(203,66,81,'02  選頭能到底、可平順轉動、輕提時仍能保持的最小檔。不同批次實物均需確認。',9.45)
    paragraph(203,86,81,'03  H1 預設用 500。若其他檔合適，按後綴選 STL，並於工作簿第 12 頁記錄後更新 M01。',9.45)
    image('coupon',12,114,165,41.25)
    for i,w in enumerate(STEPS):
        text(94.5+165/88*(i-2.5)*13.8,158,f'{w:.2f}',10.5,TEAL,'num','mid')
    text(94.5,166,'00_NeckFit.stl    /    100% 原尺寸    /    以與胸腔相同的工藝試配',8.9,GRAY,'regular','mid')
    heading(183,118,'幾何驗證與實物界限')
    value=min(r['clearance_mm'] for r in get('fit')['assembly_swept_envelope'].values())
    paragraph(183,128,100,f'按 Ø10.40 旋轉包絡檢查 6 個組裝姿勢，與手臂的最小淨距約 {value:.2f} mm。半透明參考不計入成品。',9.5)
    paragraph(183,146,100,'假設接觸孔徑 4.85–4.98，則每側需要內收 0.075–0.010 mm。這是幾何預壓量，不能推算實際插拔力或壽命。',9.5)
    rect(12,174,272,16,CREAM,rad=1)
    text(16,179.4,'公開參考不是原廠公差。A 列頸柱高 5.793、寬 4.96、底孔 4.98；B 的建模值為孔徑 4.85。專案採開槽彈性柱並以實樣定版。',9.1,ORANGE,'bold')
    for x,t,url in [(16,'A   Kyle Swan  /  Dimensions for Minifigure',SOURCE),(109,'B   3D Nato  /  Modeling the Head',ALT_SOURCE)]:
        text(x,185.6,t,8.4,TEAL,'latin');pdf.linkURL(url,(x*mm,22*mm,(x+86)*mm,27*mm),relative=0)
    pdf.showPage()


def thumb(path,source):
    img=Image.open(WORK/(source+'.png')).convert('RGBA')
    img=img.crop(img.getbbox());img.thumbnail((246,246),Image.Resampling.LANCZOS)
    pic=Image.new('RGB',(256,256),'#E5EDEF');pic.paste(img,((256-img.width)//2,(256-img.height)//2),img)
    b=BytesIO();pic.save(b,'PNG')
    with ZipFile(OUT/path,'a',compression=ZIP_DEFLATED) as z:
        if 'thumbnails/Thumbnail.png' not in z.namelist():z.writestr('thumbnails/Thumbnail.png',b.getvalue())
        assert z.testzip() is None


if __name__=='__main__':
    cover();stack();dfm()
    for i,g in enumerate(GROUPS):mold(g,i)
    check();process();references()
    if DIRECT:neck_sheet()
    pdf.save()
    thumb(TOOL_NAME+'.FCStd','open');thumb(BODY_NAME+'.FCStd','dfm')
