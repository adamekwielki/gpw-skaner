import yfinance as yf, pandas as pd, warnings, logging, time; warnings.filterwarnings('ignore'); logging.disable(50)
base=[c[:-3] for c in pd.read_pickle('d.pkl')['Close'].columns]
more='''GTN RAF PBG CZT ABS ACG AGT AMB APL ATS BBD BCM BIP BST CAM CEZ DGA ECH EFK EMP EUC FTE HRS IMP INK KCI LRQ LSI MAK MCI MEX MSP NVT OTM PAT PCE PLZ PRT QNT RHD RLP RMK SFG SMT SNW STF STP SWG SYG TRI TSG UNI WIK WXF ZEP ZMT ZUK
06N 08N 4MS AAT ADV ALL ALI AML AOL APN ARH ARE ARR ASM ASP ATD ATG ATL ATP ATS AUG AWM BAH BBT BIO BKM BML BOW BRA BRH BTC BVT CAP CDL CEI CFI CFS CLE CLC CMR COR CPA CPD CPI CPL CTG CTS CZT DBE DCR DEK DEL DNS DOK DPL DRG DTR EAH EDI EEX EKP ELK ELZ EMC ENE ENI ENP ERB ERG ESG EST ETL FEE FER FMG FON FOR FSG GEA GIF GLC GMT GOB GOP GRC GTC HEL HRP HMI IBC IFI IFR IIA IMC IMS INC INL INP INT IPE IPO IRL ITB IZB IZO IZS JJO JWC JWW K2H KBD KDM KER KGL KOM KPD KPI KRI KRK KSG KVT LAB LBT LEN LKD LTX LVC LWB MAB MFO MGT MIR MLG MLK MLS MOJ MON MOV MSW MSZ MVP MWT MXC MZA NCT NNG NTU NTV NVA NVG OBL OEX OND OPG OTS PCX PCF PEN PGM PHN PJP PLI PMA PMP PND POZ PPS PRI PRM PRO PSW PTG PTW PUE PUR PWX RAE REG REM RES RFK RNC RNK RON RPC RWL SAN SCO SEK SEN SES SFS SGR SHD SHO SHG SIM SKA SKH SKL SKN SKT SLZ SNK SNX SOK SOL SON SPH SPL STS SUN SVE SVRS SWM TAR TIM TLX TMR TLO TOW TRR TXM TXN UCG UFC UNF ULG ULM URT VIN VRB VRG VTL VVD WAX WOJ WPR WTN WSE XPL YRL ZAP ZKA ZWC ZUE'''.split()
t=sorted(set(more)-set(base)); fr=[]
for i in range(0,len(t),50):
    fr.append(yf.download([x+'.WA' for x in t[i:i+50]],start='2013-01-01',auto_adjust=True,progress=False,threads=True)); time.sleep(1.5)
d=pd.concat(fr+[pd.read_pickle('d.pkl')],axis=1).sort_index(); n=d['Close'].notna().sum(); g=n[n>130].index
d=d.loc[:,d.columns.get_level_values(1).isin(g)]; d.to_pickle('dw.pkl'); print('spółek',len(g),'poza listą skanera',len(set(g)-{b+'.WA' for b in base}))
C=d['Close']; dd=C.ffill().iloc[-1]/C.max()-1; ex=[x for x in g if x[:-3] not in base]; print('spadek >80% od szczytu poza listą:',(dd[ex]<-.8).sum(), ' w skanerze:',(dd[[b+'.WA' for b in base if b+'.WA' in g]]<-.8).sum())
for s in ('ETFBW20TR.WA','WIG20.WA','ETFBM40TR.WA','EPOL'):
    x=yf.download(s,start='2013-01-01',auto_adjust=True,progress=False)['Close'].squeeze().dropna(); print(s,len(x),x.index[0].date() if len(x) else ''); x.to_pickle('i_'+s+'.pkl')
