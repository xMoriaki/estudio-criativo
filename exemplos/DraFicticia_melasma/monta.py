"""EXEMPLO DE TÉCNICA, não de cara: cada caso é um caso (AGENTS.md). Personagem fictícia: numa médica real entram a foto e os registros dela.
Antes: python tools/fontes.py instalar exemplos/DraFicticia_melasma/material/fontes_usadas
Uso: python monta.py 1 3   (provas em out/_rascunho/exemplo_dra/)   |   python monta.py faixa   (PSD da faixa, na mesma pasta)"""
import os, sys; AQUI=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(AQUI,'..','..','tools'))
import pcserve; from lamina import Lamina, rodar, cabe as _cabe
D='in/_exemplo_dra/'; PROVA='out/_rascunho/exemplo_dra/'; pcserve.material(os.path.join(AQUI,'material'),os.path.join(pcserve.TRAB,D))
NR,NI,HL,HS='NotoSerifDisplay-Wd625Wg300','NotoSerifDisplay-Wd625Wg300Italic','HankenGrotesk-Light','HankenGrotesk-SemiBold'; MAO='NothingYouCouldDo'
cabe=lambda f,t,w: _cabe(f,t,w,-35)
CREME='#F6EEDF'; MEL='#F3C98A'; CAFE='#2A1C10'
class L(Lamina):      # só o que é deste caso: pasta, negrito, assinatura e a hora do dia
    def foto(s,arq,nome,c=(540,675),esc=96.4,limpa=True): return super().foto(D+arq,nome,c,esc,limpa)
    def cx(s,*a,**k): return super().cx(*a,fneg=HS,**k)
    def assina(s,cor):
        s.t('Dra. Helena Prado',72,1244,HS,28,cor,'ASSINATURA'); s.t('MÉDICA · DERMATOLOGIA · CRM-SP 000000 · RQE 00000',72,1278,HL,24,cor,'REGISTRO',tracking=15)
    def hora(s,h,cor): s.t(h,1008,1138,NI,84,cor,'HORA',align='right')
def l1(s):
    s.foto('capa_b_original.jpg','RETRATO (ficticio, IA)')
    s.degrade('#2B1B0E',90,[[0,96],[0.32,80],[0.56,0],[1,0]],'SOMBRA PARA O TEXTO')
    s.hora('7h',CREME)
    s.t('Seu melasma',66,842,NR,168,CREME,'TITULO 1',tracking=-35); s.t('não espera',66,990,NR,168,CREME,'TITULO 2',tracking=-35)
    i,b=s.t('o verão.',330,1138,NI,168,MEL,'TITULO 3',tracking=-35)
    s.cx('A luz de todos os dias já conta.',72,1062,230,120,HL,29,CREME,'APOIO',neg=('todos os dias',),leading=37)
    s.fio(72,1190,936,1.5,CREME); s.assina(CREME)
def l3(s):
    s.foto('janela_original.jpg','PAREDE COM LUZ')
    s.hora('10h',CAFE)
    s.t('A luz entra',66,400,NR,186,CAFE,'TITULO 1',tracking=-35); i,b=s.t('pela',66,566,NR,186,CAFE,'TITULO 2',tracking=-35)
    s.t('janela.',round(b[2])+44,566,NI,186,CAFE,'TITULO 3',tracking=-35)
    s.fio(74,650,1.5,234,CAFE)
    s.cx('O vidro comum barra a UVB, mas deixa passar a luz visível e boa parte da UVA.',112,750,470,150,HL,34,CAFE,'CORPO',neg=('luz visível','boa parte da UVA'),leading=45)
    s.assina(CAFE)
def l2(s):
    s.foto('parede8_original.jpg','PAREDE 8H'); s.hora('8h',CAFE)
    s.t('Não é',62,400,NR,230,CAFE,'TITULO 1',tracking=-35); s.t('descuido.',196,616,NI,cabe(NI,'descuido.',812),CAFE,'TITULO 2',tracking=-35)
    s.fio(440,712,1.5,226,CAFE)
    s.cx('Melasma é uma condição crônica.',478,756,300,95,HL,34,CAFE,'CORPO 1',leading=45); s.cx('Luz, hormônios e genética participam.',478,846,430,95,HL,34,CAFE,'CORPO 2',neg=('Luz, hormônios e genética',),leading=45)
    s.assina(CAFE)
def l4(s):
    s.foto('filtro2_original.jpg','FILTRO COM COR'); s.hora('12h',CAFE)
    z=cabe(NR,'Filtro com cor',936); i,b=s.t('Filtro com',66,262,NR,z,CAFE,'TITULO 1',tracking=-35); s.t('cor',round(b[2])+36,262,NI,z,'#A4501F','TITULO 2',tracking=-35)
    s.t('protege de mais luz.',68,406,NR,cabe(NR,'protege de mais luz.',936),CAFE,'TITULO 3',tracking=-35)
    s.cx('Os pigmentos, como os óxidos de ferro, ajudam contra a luz visível.',72,478,660,100,HL,34,CAFE,'CORPO',neg=('óxidos de ferro','luz visível'),leading=45)
    s.assina(CAFE)
def l5(s):
    s.foto('fimtarde_original.jpg','PAREDE 17H'); s.hora('17h',CREME)
    s.t('Controlar',62,420,NR,cabe(NR,'Controlar',936),CREME,'TITULO 1',tracking=-35)
    z=cabe(NR,'não é apagar.',640); i,b=s.t('não é',346,590,NR,z,CREME,'TITULO 2',tracking=-35); s.t('apagar.',round(b[2])+34,590,NI,z,MEL,'TITULO 3',tracking=-8)
    s.cx('As manchas podem voltar. Por isso o tratamento é um acompanhamento, não um procedimento único.',72,744,425,200,HL,34,CREME,'CORPO',neg=('podem voltar','acompanhamento'),leading=45)
    s.assina(CREME)
def l6(s):
    s.foto('caderno_original.jpg','MESA E FOLHA')
    s.t('Na consulta,',66,226,NR,176,CREME,'TITULO 1',tracking=-35); s.t('eu olho:',430,400,NI,176,MEL,'TITULO 2',tracking=-35)
    T='#231C18'
    for k,t in enumerate(('seu tom de pele','sua rotina de luz','hormônios e remédios','o que você já tentou')):
        i,b=s.t(t,186,620+118*k,MAO,64,T,'LISTA '+t); s.props(i,blend='Multiply',opacity=0.92); s.gira(i,(-0.8,-0.3,-1.0,-0.5)[k],(186,620+118*k))
    i,b=s.t('19h',904,560,MAO,50,T,'HORA',align='right'); s.props(i,blend='Multiply',opacity=0.92)
    s.assina(CREME)
def l7(s):
    s.foto('convite_original.jpg','RETRATO (ficticio, IA)',(583,729),104.1)
    for t,y in (('Vamos olhar a',204),('sua pele',344)): s.t(t,66,y,NR,156,CAFE,'TITULO '+t,tracking=-35)
    s.t('com calma?',416,484,NI,cabe(NI,'com calma?',590),'#A4501F','TITULO com calma',tracking=-35)
    s.fio(74,560,1.5,126,CAFE); s.cx('Agende uma avaliação.',112,580,250,110,HS,38,CAFE,'CONVITE',leading=46)
    s.t('amanhã',72,1138,NI,84,CAFE,'HORA'); s.assina(CAFE)
LAM={1:('01_capa',l1),2:('02_descuido',l2),3:('03_janela',l3),4:('04_cor',l4),5:('05_controlar',l5),6:('06_consulta',l6),7:('07_convite',l7)}
if __name__=='__main__': rodar(LAM,'DraFicticia_melasma',PROVA,'#B8976A',grao=(14,0.55),classe=L)
