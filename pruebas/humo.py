# Prueba de humo de FRIDAY Móvil y FRIDAY Casa (la corre GitHub en cada cambio).
# Abre las dos apps en un Chromium sin internet y revisa que arranquen sin errores,
# que las versiones coincidan y que no se haya colado ninguna llave.
import asyncio, json, os, re, subprocess, sys, time
from playwright.async_api import async_playwright

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUERTO = 8771; BASE = f'http://localhost:{PUERTO}/'
mal = []
def ok(nombre, cond, extra=''):
    print(('ok   ' if cond else 'MAL  ') + nombre, '' if cond else str(extra)[:300], flush=True)
    if not cond: mal.append(nombre)

# archivos
vj = json.load(open(os.path.join(RAIZ, 'version.json'), encoding='utf-8'))
for m in ('manifest.json', 'manifest-panel.json'):
    j = json.load(open(os.path.join(RAIZ, m), encoding='utf-8'))
    ok(f'{m}: íconos presentes', all(os.path.exists(os.path.join(RAIZ, i['src'])) for i in j['icons']))
sw = open(os.path.join(RAIZ, 'sw.js'), encoding='utf-8').read()
ok('sw.js tiene nombre de caché', re.search(r"const CACHE='friday-movil-\d+'", sw))
PROHIBIDO = [r'gsk_[A-Za-z0-9]{40,}', r'AIza[0-9A-Za-z_\-]{35}', r'-----BEGIN [A-Z ]*PRIVATE KEY-----']
PUBLICOS = {'nombre@gmail.com', 'bufalabs.ar@gmail.com'}   # el contacto público de BufaLabs
for f in os.listdir(RAIZ):
    if f.endswith(('.html', '.js', '.json', '.txt', '.md')):
        s = open(os.path.join(RAIZ, f), encoding='utf-8', errors='replace').read()
        for r in PROHIBIDO:
            if re.search(r, s): ok(f'{f}: sin llaves', False, r)
        otros = set(re.findall(r'[A-Za-z0-9._%+-]+@(?:gmail|hotmail|outlook|yahoo)\.com', s)) - PUBLICOS
        if otros: ok(f'{f}: sin mails personales', False, f'{len(otros)} mail(s)')
    if f in ('tv-pairing.json', '.env') or 'privad' in f.lower(): ok(f'{f} no se publica', False)

async def abrir(b, pagina, vista):
    c = await b.new_context(viewport=vista, service_workers='block'); p = await c.new_page(); errs = []
    p.on('pageerror', lambda e: errs.append(str(e)))
    await p.route('**/*', lambda r: r.continue_() if r.request.url.startswith(BASE) else r.abort())
    await p.goto(BASE + pagina); await p.wait_for_timeout(3000)
    return c, p, errs

async def main():
    pw = await async_playwright().start(); b = await pw.chromium.launch()
    # el celu
    c, p, errs = await abrir(b, 'index.html', {'width': 390, 'height': 844})
    v = await p.evaluate('VERSION')
    ok(f'Móvil {v} arranca', await p.evaluate("!!document.getElementById('face')"))
    ok('Móvil: versión igual a version.json', v == vj['version'], (v, vj['version']))
    ok('Móvil: novedades de esta versión', await p.evaluate('NOVEDADES_M.version') == v)
    # el puente con la compu: entiende cuándo se lo piden, y no se confunde
    r = await p.evaluate("()=>['Seguimos en la compu','traé lo de la compu','mandá esta foto a la compu','apagá la compu','abrí Spotify en la compu'].map(t=>PUENTE.pide(t)||'-').join()")
    ok('Móvil: seguir en la compu', r == 'charla,traer,archivo,-,-', r)
    # la plata: anotar hablando, lo de todos los meses y las cuentas
    r = await p.evaluate("""()=>{
      localStorage.removeItem('fm.plata'); localStorage.removeItem('fm.gastos');
      plata={entradas:[], fijos:[]};
      const out={};
      out.gasto = plDeTexto('gasté 3 mil en el súper', false);
      out.farmacia = plDeTexto('pagué 12.500 en la farmacia', false);
      out.fijo = !!plFijoNuevo('Jubilación 280 mil el 10');
      out.cobre = plDeTexto('cobré la jubilación', false);
      const r = plResumen(0);
      out.entro=r.entro; out.gasto_total=r.gasto; out.queda=r.queda;
      out.rubro = plRubro('farmacia san juan')[0];
      out.queda_txt = gastoDeVoz('¿cuánto me queda?');
      out.en_remedios = gastoDeVoz('cuánto gasté en remedios');
      out.nada = plDeTexto('qué lindo día', false);
      return out;
    }""")
    ok('Plata: anota un gasto hablando', '3.000' in (r['gasto'] or ''), r['gasto'])
    ok('Plata: entiende 12.500', r['gasto_total'] == 15500, r['gasto_total'])
    ok('Plata: carga lo de todos los meses', r['fijo'])
    ok('Plata: «cobré la jubilación» usa el monto de siempre', r['entro'] == 280000, r['cobre'])
    ok('Plata: saca la cuenta de lo que queda', r['queda'] == 264500, r['queda'])
    ok('Plata: ordena por rubro', r['rubro'] == 'remedios', r['rubro'])
    ok('Plata: contesta cuánto queda', '264.500' in (r['queda_txt'] or ''), r['queda_txt'])
    ok('Plata: contesta por rubro', '12.500' in (r['en_remedios'] or ''), r['en_remedios'])
    ok('Plata: no anota cualquier cosa', r['nada'] == '', r['nada'])
    await p.evaluate("showSheet('plata')"); await p.wait_for_timeout(600)
    ok('Plata: la hoja se abre y muestra el mes', await p.evaluate("document.querySelectorAll('#plLista .pl-mov').length") == 3)
    # Móvil 7.1: el enojo con paciencia (el mismo núcleo que la compu y la tablet), escuchar obligatorio, una sola FRIDAY
    m71 = await p.evaluate(r"""()=>{ const o={};
      emoPoner('tranquila',0); emoSentir('sos un tonto'); o.tonto = emoNivel()===0 && emoAhora().estado==='ofendida' && /paciencia/.test(emoPromptCelu());
      emoSentir('sos un boludo'); o.boludo = emoNivel()===1 && /milanesa/.test(emoPromptCelu());
      emoPoner('tranquila',0); emoSentir('hijo de puta'); o.hdp = emoNivel()===2;
      emoSentir('perdón'); o.perdon = emoAhora().estado==='ofendida';
      emoPoner('tranquila',0); emoSentir('che boludo poné música'); o.cheBoludo = emoAhora().estado==='tranquila';
      emoPoner('tranquila',0); emoSentir('sos un tonto'); EMO.golpes.forEach(g=>g.t-=4*60000); o.pasa = emoAhora().estado==='tranquila';
      emoPoner('tranquila',0);
      o.puerta = !!document.getElementById('micGate') && typeof micPuerta==='function';
      o.una = S.trato==='nombre' && S.voice==='__elena' && S.convo===true && document.getElementById('cfVoice').closest('[hidden]')!==null;
      return o; }""")
    ok('Celu: con un «tonto» tiene paciencia', m71['tonto'], m71)
    ok('Celu: «sos un boludo» es nivel 1 (de nene)', m71['boludo'], m71)
    ok('Celu: una sola puteada fuerte no la lleva a lo duro', m71['hdp'], m71)
    ok('Celu: el perdón de algo fuerte la deja ofendida un rato', m71['perdon'], m71)
    ok('Celu: «che boludo» no la ofende', m71['cheBoludo'], m71)
    ok('Celu: lo leve se le pasa rápido', m71['pasa'], m71)
    ok('Celu: escuchar es obligatorio (la puerta del micrófono)', m71['puerta'], m71)
    ok('Celu: una sola FRIDAY (menos cosas para elegir)', m71['una'], m71)
    # Móvil 7.0: llamar, tu súper y el menú «Todo»
    m7 = await p.evaluate(r"""()=>{ const o={}; closeSheets();
      localStorage.removeItem('fm.contactos'); contactos=[]; localStorage.removeItem('fm.supers'); supers=[];
      const n=q=>norm(q).replace(/[¿?¡!.,]/g,' ').replace(/\s+/g,' ').trim();
      ctAgregar('Mamá','3534123456','mama'); ctAgregar('Juan Pérez','+54 9 353 555 1234'); ctAgregar('Juan Gómez','0353 15 444 5555');
      o.mama = llamarDeVoz(n('llamá a mamá')); o.mimama = llamarDeVoz(n('llamale a mi mamá'));
      o.juan = llamarDeVoz(n('llamá a juan')); o.amb = llamarDeVoz(n('llamá a la ambulancia'));
      o.nuevo = llamarDeVoz(n('llamá a roberto')); o.numero = llamarDeVoz(n('353 487 1234')); o.guardado = contactos.some(c=>c.n==='Roberto' && c.tel==='3534871234');
      o.wa = llamarDeVoz(n('mandale un whatsapp a mamá diciendo que llego tarde'));
      o.noRecordatorio = llamarDeVoz(n('llamame mañana a las 9')) === '' && llamarDeVoz(n('como se llama esa canción')) === '';
      o.waNum = ctWa('0353 15 444 5555');
      o.voy = superDeVoz(n('voy al chango más')); o.si = superDeVoz(n('sí'));
      o.socio = supers[0] && supers[0].socio === true && supers[0].ben && supers[0].ben.d.includes(1);
      o.dias = superDeVoz(n('los jueves hay 20% en carrefour')); o.carre = (supers.find(s=>s.id==='carrefour')||{}).ben;
      o.hoyLunes = superHoyLista(1).length === 1 && superHoyLista(2).length === 0;
      o.prompt = /ChangoMás \(socio de MásClub\)/.test(systemPrompt()) && /Libreta de llamadas: .*Mamá/.test(systemPrompt());
      showSheet('compras'); o.superCard = !!document.querySelector('#cmSuper .sp-mi');
      document.getElementById('menuBtn').click(); o.todo = openSheet==='todo' && document.querySelectorAll('#tdGrid .td-it').length >= 15;
      renderTodo('remedios'); o.buscar = document.querySelectorAll('#tdGrid .td-it').length === 1;
      document.querySelector('#sh-todo [data-sheet="menu"]').click(); o.ajustes = openSheet==='menu' && /Ajustes/.test(document.querySelector('#sh-menu h3').textContent);
      o.tabTodo = document.querySelector('#tabs [data-tab="todo"]').classList.contains('on');
      closeSheets(); renderTodo(''); localStorage.removeItem('fm.contactos'); contactos=[]; localStorage.removeItem('fm.supers'); supers=[];
      return o; }""")
    ok('Llamar: «llamá a mamá»', m7['mama'] == 'Llamando a Mamá.', m7)
    ok('Llamar: «a mi mamá» también', m7['mimama'] == 'Llamando a Mamá.', m7)
    ok('Llamar: si hay dos Juan, pregunta', 'cuál' in m7['juan'], m7)
    ok('Llamar: emergencias', 'Ambulancia' in m7['amb'], m7)
    ok('Llamar: alguien nuevo pide el número y lo guarda', 'número' in m7['nuevo'] and m7['guardado'], m7)
    ok('Llamar: WhatsApp con mensaje', 'WhatsApp' in m7['wa'], m7)
    ok('Llamar: «llamame mañana» no es una llamada', m7['noRecordatorio'], m7)
    ok('Llamar: número de WhatsApp con 549', m7['waNum'] == '5493534445555', m7)
    ok('Súper: pregunta si sos socio', 'socio' in m7['voy'], m7)
    ok('Súper: socio de MásClub, los lunes', m7['socio'], m7)
    ok('Súper: «los jueves hay 20% en Carrefour»', m7['carre'] and m7['carre']['d'] == [4] and m7['carre']['txt'].startswith('20%'), m7)
    ok('Súper: sabe qué día conviene', m7['hoyLunes'], m7)
    ok('Súper y libreta: el cerebro los sabe', m7['prompt'], m7)
    ok('Súper: aparece en Compras', m7['superCard'], m7)
    ok('Todo: muestra cada cosa que hace', m7['todo'], m7)
    ok('Todo: el buscador', m7['buscar'], m7)
    ok('Todo: los ajustes aparte', m7['ajustes'], m7)
    ok('Todo: la pestaña se marca', m7['tabTodo'], m7)
    r2 = await p.evaluate("""()=>{
      const o=syncLocal(); const g=Object.keys(o).filter(k=>k[0]==='g');
      const antesG=gastos().length, antesF=(plata.fijos||[]).length;
      syncApply([{id:'g:abc123', v:{t:'gasto', m:5000, q:'el kiosco', at:Date.now()}},
                 {id:'g:fZZ9', v:{fijo:1, t:'entra', q:'Sueldo', m:500000, dia:5, ultimo:''}}]);
      return {g:g.length, fijo:g.some(k=>k.startsWith('g:f')), entra:g.some(k=>o[k].t==='entra'),
              gastoNuevo:gastos().length-antesG, fijoNuevo:(plata.fijos||[]).length-antesF,
              queda:plResumen(0).queda};
    }""")
    ok('Plata: la manda a los otros aparatos', r2['g'] >= 4 and r2['fijo'] and r2['entra'], r2)
    ok('Plata: recibe lo que anotaron en la compu', r2['gastoNuevo'] == 1 and r2['fijoNuevo'] == 1, r2)
    ok('Plata: la cuenta sigue cerrando', r2['queda'] == 259500, r2['queda'])
    r3 = await p.evaluate("""async()=>{
      const out={};
      out.sinCandado = Candado.abierto();                       // sin candado, todo abierto
      await Candado.ponerPin('2468');                           // como si el celu no tuviera huella
      out.puesto = Candado.puesto();
      out.guardaPin = (LS.get('candado',{}).pin||'').length>20 && !JSON.stringify(LS.get('candado',{})).includes('2468');
      Candado.cerrar();
      out.cerrado = !Candado.abierto();
      renderPlata();
      out.tapa = !document.getElementById('plCandado').hidden && document.getElementById('plCuerpo').hidden;
      out.menuMudo = (document.getElementById('plMenuTxt')||{}).textContent;
      out.vozMuda = gastoDeVoz('¿cuánto me queda?');
      out.anota = gastoDeVoz('gasté 2 mil en el kiosco');
      out.cerebroMudo = gastosPrompt().includes('candado') && !gastosPrompt().includes('$');
      out.malPin = await Candado.abrirConPin('1111');
      out.buenPin = await Candado.abrirConPin('2468');
      renderPlata();
      out.abierta = document.getElementById('plCandado').hidden;
      Candado.sacar(); renderPlata();
      return out;
    }""")
    ok('Candado: sin candado, la plata se ve', r3['sinCandado'])
    ok('Candado: guarda una huella del PIN, no el PIN', r3['guardaPin'], r3['guardaPin'])
    ok('Candado: con candado tapa la hoja', r3['tapa'] and r3['cerrado'])
    ok('Candado: el menú no muestra el saldo', r3['menuMudo'] == 'Con candado', r3['menuMudo'])
    ok('Candado: por voz no dice números', 'candado' in (r3['vozMuda'] or '').lower(), r3['vozMuda'])
    ok('Candado: igual te anota el gasto, sin montos', r3['anota'] == 'Listo, lo anoté.', r3['anota'])
    ok('Candado: el cerebro tampoco los ve', r3['cerebroMudo'])
    ok('Candado: un PIN equivocado no abre', r3['malPin'] is False)
    ok('Candado: el PIN correcto abre', r3['buenPin'] and r3['abierta'])
    r3 = await p.evaluate("""async()=>{
      // candado con PIN puesto, tapando también las compras
      await Candado.ponerPin('123456'); const cfg=Candado.cfg(); cfg.que='todo'; Candado.guardar(cfg); Candado.cerrar();
      showSheet('compras'); const tapadaC = !$('cmCandado').hidden && $('cmCuerpo').hidden;
      // «solo la plata»: las compras se abren igual
      const c2=Candado.cfg(); c2.que='plata'; Candado.guardar(c2); cmCandadoUI();
      const abiertaC = $('cmCandado').hidden && !$('cmCuerpo').hidden;
      const plataIgual = Candado.protege('plata');
      const ok = await Candado.abrirConPin('123456');
      Candado.sacar();
      return {tapadaC, abiertaC, plataIgual, ok};
    }""")
    ok('Candado: puede tapar también las compras', r3['tapadaC'], r3)
    ok('Candado: si elegís solo la plata, las compras se abren', r3['abiertaC'], r3)
    ok('Candado: la plata siempre queda tapada', r3['plataIgual'], r3)
    ok('Candado: el PIN abre', r3['ok'], r3)
    r4 = await p.evaluate("""()=>{
      plata={entradas:[], fijos:[]}; LS.set('gastos',[]); LS.set('plata',plata);
      plDeTexto('cobré 300 mil de la jubilación', false); plDeTexto('gasté 20 mil en el súper', false);
      LS.set('compras',[{id:'1',t:'leche',h:false},{id:'2',t:'pan',h:true}]);
      const abierto=diaPlataTxt().join(' | ');
      Candado.cerrar();
      const out={abierto, dispara:DIA_RE.test('como venimos') && DIA_RE.test('que tengo hoy') && !DIA_RE.test('como estas')};
      return out;
    }""")
    ok('El día: junta la plata y el changuito', '$280.000' in r4['abierto'] and 'changuito' in r4['abierto'], r4['abierto'])
    ok('El día: entiende «¿cómo venimos?»', r4['dispara'])
    r5 = await p.evaluate("""async()=>{
      await Candado.ponerPin('123456'); Candado.cerrar();
      const t=diaPlataTxt().join(' | '); Candado.sacar();
      return {t, mudo: t.includes('candado') && !t.includes('280.000')};
    }""")
    ok('El día: con candado no dice la plata', r5['mudo'], r5['t'])
    # La app de Android no trae la voz del sistema: speak() no hace nada y tampoco avisa.
    # FRIDAY se tiene que dar cuenta sola y pasar a su propia voz, que es un audio y sí suena.
    v = await p.evaluate("""async()=>{
      const out={}, vs=speechSynthesis.speak, vp=window.elenaPedir, vg=speechSynthesis.getVoices;
      let pedidos=[];
      speechSynthesis.speak=()=>{};                       // como el WebView: ni habla ni se queja
      speechSynthesis.getVoices=()=>[];
      window.elenaPedir=t=>{ pedidos.push(t); return Promise.resolve(new Blob([1])); };
      sinVozPropia=false; LS.set('sinVozPropia', false); S.voz=true; S.voice=''; sayGen++; elena.falla=0;
      say('Hola, probando.');
      out.alToque = pedidos.length;                       // todavía no: le damos su chance a la del celu
      await new Promise(f=>setTimeout(f, 3200));
      out.seDioCuenta = sinVozPropia;
      out.estado = {speaking:speechSynthesis.speaking, pending:speechSynthesis.pending, falla:elena.falla, usaE:usaElena(), q:elena.q.length, playing:elena.playing, gen:sayGen, voz:S.voz, voice:S.voice};
      out.repitioEsta = pedidos.join(' ').includes('Hola, probando');
      pedidos=[]; say('Y la que viene también.');
      out.laQueSigue = pedidos.length > 0;                // ya sin esperar los 2,5 s
      speechSynthesis.speak=vs; window.elenaPedir=vp; speechSynthesis.getVoices=vg;
      sinVozPropia=false; LS.set('sinVozPropia', false); stopVoice();
      return out;
    }""")
    ok('Voz: primero le da su chance a la voz del celular', v['alToque'] == 0)
    ok('Voz: si no arranca en 2,5 s, se da cuenta de que el aparato no tiene voz', v['seDioCuenta'])
    ok('Voz: y repite ESTA respuesta con la suya, no la próxima', v['repitioEsta'], v.get('estado'))
    ok('Voz: de ahí en más va derecho a la suya, sin esperar', v['laQueSigue'])
    ok('Móvil: sin errores de JS', not errs, errs[:3])
    await c.close()
    # la tablet
    c, p, errs = await abrir(b, 'panel.html', {'width': 1280, 'height': 800})
    v = await p.evaluate('VERSION')
    ok(f'Casa {v} arranca', await p.evaluate("!!document.getElementById('dock')"))
    await p.evaluate("try{ document.getElementById('tap').click(); }catch(e){}"); await p.wait_for_timeout(2500)
    ok('Casa: escenas en el inicio', await p.evaluate("document.querySelectorAll('#ctl .esc').length") > 0)
    # las tareas de la casa (6.9): de quién es cada una, las secciones y la fichita
    t = await p.evaluate("""()=>{
      const out={};
      S.familia={apellido:'Bufalo', miembros:['Pedro','Sofi','Mamá']}; saveS();
      tareas=[]; LS.set('tareas',[]);
      // dictada con el dueño adentro del texto, que es como habla la gente
      tareaNueva('juntar la caca del perro la hace Sofi', 'diaria', '', '', 10);
      const t1=tareas[0];
      out.saca = t1.t==='Juntar la caca del perro' && (t1.rota||[]).join()==='Sofi';
      // y con el campo de siempre, turnándose
      tareaNueva('lavar los platos', 'diaria', '21', 'Pedro, Sofi', 20);
      const t2=tareaBuscar('lavar los platos');
      out.turnan = (t2.rota||[]).join()==='Pedro,Sofi' && t2.hora==='21:00' && t2.pts===20;
      // «cualquiera» se respeta
      tareaNueva('regar las plantas', 'semanal', '', 'cualquiera', 10);
      out.cualquiera = (tareaBuscar('regar las plantas').rota||[]).length===0;
      // el dibujito sale solo de lo que dice la tarea
      out.ico = tareaIco(t1)==='🐶' && tareaIco(t2)==='🍽️' && tareaIco({t:'cualquier cosa'})==='🧽';
      // la pantalla, con sus secciones
      osOpen('tareas'); renderTareas();
      const h=document.getElementById('pTar').textContent;
      out.secciones = h.includes('Hoy') && h.includes('Todas') && h.includes('Sofi');
      out.sinInterrogante = !h.includes('?');
      // marcar y deshacer
      const antes=tareas.find(x=>x.id===t1.id).hechos.length;
      tareaMarcar(t1, 'Sofi'); const medio=t1.hechos.length;
      tareaDesmarcar(t1);
      out.deshacer = antes===0 && medio===1 && t1.hechos.length===0 && t1.turno===0;
      // la fichita
      tedShow(t1.id);
      out.ficha = !!document.getElementById('tedT') && document.getElementById('tedT').value==='Juntar la caca del perro'
        && document.querySelectorAll('#tedQ button').length===4;
      ted.rota=['Mamá']; ted.pts=25; tedGuardar();
      const t1b=tareas.find(x=>x.id===t1.id);
      out.guarda = (t1b.rota||[]).join()==='Mamá' && t1b.pts===25 && !document.getElementById('ted');
      return out;
    }""")
    ok('Casa: saca de quién es del texto dictado', t['saca'])
    ok('Casa: anota turnos, hora y puntos', t['turnan'])
    ok('Casa: respeta «cualquiera»', t['cualquiera'])
    ok('Casa: cada tarea con su dibujito', t['ico'])
    ok('Casa: las tareas van por secciones', t['secciones'])
    ok('Casa: ya no quedan con «?»', t['sinInterrogante'])
    ok('Casa: se puede deshacer una tarea marcada', t['deshacer'])
    ok('Casa: la fichita abre con lo que había', t['ficha'])
    ok('Casa: y guarda de quién es y los puntos', t['guarda'])
    # «Que te conteste por donde estás parado»: la tablet le avisa a la compu que la estás
    # usando, y la compu decide dónde habla. Esto se perdió una vez sin que nadie se enterara
    # (se había tocado la copia de /app/ del sitio, que el espejo pisa cada seis horas), así que
    # ahora lo mira una prueba: si vuelve a desaparecer, se entera acá.
    cerca = await p.evaluate("""()=>{
      const out={}, vs=FSync.send, vo=FSync.on, vd=pcDev;
      let mandado=[];
      FSync.send=o=>{ mandado.push(o); }; FSync.on=()=>true; window.pcDev=()=>'pc1';
      cercaUlt=0; os.tocoAt=Date.now()-3000;
      avisarCerca(true);
      out.manda = mandado.filter(o=>o.k==='cerca').map(o=>({to:o.to, toco:o.toco}));
      mandado=[]; avisarCerca(false);                 // recién avisó: no repite
      out.noRepite = mandado.filter(o=>o.k==='cerca').length===0;
      FSync.send=vs; FSync.on=vo; window.pcDev=vd; cercaUlt=0;
      return out;
    }""")
    ok('Casa: le avisa a la compu que estás en la tablet',
       len(cerca['manda']) == 1 and cerca['manda'][0]['to'] == 'pc1' and cerca['manda'][0]['toco'] == 3, cerca['manda'])
    ok('Casa: y no se lo repite cada dos segundos', cerca['noRepite'])
    # Casa 8.1: emociones, puteadas que escalan, colores, frase por frase, cerebro repartido, la compu con manos
    emo = await p.evaluate(r"""async () => {
      const r = {};
      const piel0 = document.querySelector('.fface .skin-a').getAttribute('stop-color');
      emoSentir('sos un tonto');
      r.paciente = emoAhora().estado === 'ofendida' && emoNivel() === 0 && /paciencia/.test(emoPrompt()) && !/milanesa/.test(emoPrompt());
      emoSentir('sos un boludo');
      r.enoja = emoAhora().estado === 'enojada' && emoNivel() === 1;
      r.n1 = /milanesa/.test(emoPrompt());
      r.color = document.documentElement.dataset.emo === 'enojada' && document.querySelector('.fface .skin-a').getAttribute('stop-color') !== piel0;
      r.cara = FACE.cur === 'angry';
      emoSentir('boludo'); emoSentir('pelotudo de mierda'); emoSentir('forro');
      r.sube = emoNivel() >= 4 && /nivel [45] de 5/.test(emoPrompt());
      r.furiosa = FACE.cur === 'furiosa' || (faceApply(), FACE.cur === 'furiosa');
      r.regla = /REGLA QUE NO SE ROMPE/.test(prompt());
      r.vozEnojada = tonoDe('Callate, boludo.').r > 8;
      emoSentir('perdón, no quise');
      r.perdon = EMO.estado !== 'enojada' && emoNivel() === 0;
      emoSentir('sos un tonto');
      fraseEmpieza('Sos un salame.'); const c1 = FACE.cur;
      fraseEmpieza('¡Pero te felicito, sos un genio!'); const c2 = FACE.cur;
      r.frase = c1 === 'angry' && c2 === 'happy';
      r.vozTriste = tonoDe('Qué pena, lo siento mucho.').r < 0;
      emoPoner('tranquila', 0);
      r.calma = !document.documentElement.dataset.emo;
      // una sola puteada fuerte no la lleva a las puteadas duras; y lo fuerte dura más que lo leve
      emoPoner('tranquila', 0); emoSentir('hijo de puta'); r.hdpSolo = emoNivel() === 2 && !/pelotudo/.test(emoPrompt());
      EMO.golpes.forEach(g=>g.t-=4*60000); r.duraFuerte = emoAhora().estado === 'enojada';
      emoPoner('tranquila', 0); emoSentir('sos un tonto'); EMO.golpes.forEach(g=>g.t-=4*60000); r.pasaLeve = emoAhora().estado === 'tranquila';
      emoPoner('tranquila', 0); emoSentir('che boludo poné música'); r.cheBoludo = emoAhora().estado === 'tranquila';
      emoPoner('tranquila', 0);
      // cerebro: lo charlado va a las Lite; la que gastó lo del día se saltea
      r.plan = /lite/.test(gemPlan(false)[0]) && /^gemini-flash-latest$/.test(gemPlan(true)[0]);
      gemMarcar('gemini-flash-lite-latest', 429, 'Quota exceeded GenerateRequestsPerDayPerProjectPerModel');
      r.saltea = !gemPlan(false).includes('gemini-flash-lite-latest') && gemPlan(false).length > 2;
      gemMal = {}; LS.set('gemMal', {});
      const f0 = window.fetch; const pedidos = [];
      window.fetch = async (url, o) => { url = String(url); pedidos.push(url.replace(/key=[^&]*/, 'key=*'));
        if (/flash-lite-latest/.test(url)) return new Response('{"error":{"message":"GenerateRequestsPerDayPerProjectPerModel"}}', {status: 429});
        if (/streamGenerateContent/.test(url)) return new Response('data: {"candidates":[{"content":{"parts":[{"text":"Hola, che."}]}}]}\n\n', {status: 200});
        return f0(url, o); };
      S.gemKey = 'x'; gemModelos = {at: Date.now(), flash: [], lite: ['gemini-3.1-flash-lite'], gemma: []};
      try { r.llm = await llm([{role:'system', content:'s'}, {role:'user', content:'hola'}], () => {}); } catch (e) { r.llm = 'ERR ' + e.message; }
      r.llmModelo = state.cerebro;
      window.fetch = f0; S.gemKey = ''; gemMal = {}; LS.set('gemMal', {});
      // la compu: le pide a la FRIDAY de la PC lo que sea
      const d0 = window.pcDev, s0 = window.pcSend; let mandado = null;
      window.pcDev = () => 'pc1'; window.pcSend = async m => { mandado = m; return {ok: true, text: 'Listo, abrí Wallpaper Engine.'}; };
      r.compu = /Wallpaper Engine/.test(await compuPedir('abrí Wallpaper Engine')) && mandado && mandado.k === 'cmd';
      r.compuTag = /\[\[COMPU\|/.test(prompt());
      // de punta a punta: el cerebro contesta con marcas, la tablet las hace y no las dice
      const l0 = window.llm; let pedido = null, vuelta = 0;
      window.pcSend = async m => { pedido = m; return {ok: true, text: 'Listo, Spotify abierto.'}; };
      window.llm = async (msgs, onDelta) => { vuelta++; const t = vuelta === 1 ? 'Uf, bueno, ya va. [[CARA|enojada]] [[COMPU|abrí Spotify]]' : 'Listo, ya está.'; onDelta(t); return t; };
      S.gemKey = 'x'; await brain('abrí spotify en la compu'); await new Promise(z => setTimeout(z, 300));
      r.punta = !!pedido && pedido.text === 'abrí Spotify' && vuelta === 2 && !/\[\[/.test(document.getElementById('her').textContent);
      window.llm = l0; S.gemKey = '';
      window.pcDev = d0; window.pcSend = s0;
      return r; }""")
    for k, nombre in [('paciente', 'Casa: con un «tonto» tiene paciencia'), ('hdpSolo', 'Casa: una sola puteada no la lleva a lo duro'), ('duraFuerte', 'Casa: lo fuerte le dura más'), ('pasaLeve', 'Casa: lo leve se le pasa rápido'), ('cheBoludo', 'Casa: «che boludo» no la ofende'),
                      ('enoja', 'Casa: se enoja si la insultan'), ('n1', 'Casa: nivel 1 es «milanesa»'), ('color', 'Casa: se pone de color'),
                      ('cara', 'Casa: cara enojada'), ('sube', 'Casa: el enojo sube de a escalones'), ('furiosa', 'Casa: furiosa en los últimos'),
                      ('regla', 'Casa: nunca se niega'), ('vozEnojada', 'Casa: la voz se acelera enojada'), ('perdon', 'Casa: el perdón la calma'),
                      ('frase', 'Casa: cambia de cara frase por frase'), ('vozTriste', 'Casa: la voz triste va más lenta'), ('calma', 'Casa: vuelve al azul'),
                      ('plan', 'Casa: el cerebro reparte (Lite charla, Flash lo difícil)'), ('saltea', 'Casa: saltea el que gastó lo del día'),
                      ('compu', 'Casa: le pide cosas a la compu con manos'), ('compuTag', 'Casa: sabe que puede pedirle a la compu'), ('punta', 'Casa: de punta a punta, hace las marcas y no las lee')]:
        ok(nombre, emo.get(k), emo)
    ok('Casa: si Lite se quedó sin cupo, contesta otro', emo.get('llm') == 'Hola, che.' and emo.get('llmModelo') == 'gemini-3.1-flash-lite', emo)
    # Casa 8.2: el panel de la compu (pantalla táctil, música, programas, archivos, fondos)
    pcr = await p.evaluate(r"""async () => {
      const r = {}, env = [];
      const d0 = window.pcDev, s0 = window.pcSend, p0 = FSync.st.peers;
      window.pcDev = () => 'pc1'; FSync.st.peers = Object.assign({}, p0 || {}, {pc1: {t: Date.now(), n: 'compu'}});
      window.pcSend = async m => { env.push(m); const a = m.a;
        if (a === 'pc_fondos') return {ok: true, f: [{t: 'Neon city', id: '111'}, {t: 'Lofi', id: '222'}], total: 2};
        if (a === 'pc_buscar') return {ok: true, r: [{n: 'Tarea.docx', p: 'C:\\Users\\p\\Tarea.docx'}]};
        if (a === 'pc_volumen') return {ok: true, nivel: 40};
        if (a === 'pc_fondo') return {ok: true, t: 'Lofi'};
        if (a === 'pc_estado') return {ok: true, cpu: 20, ramUsed: 4, ramTotal: 16, diskFree: 100, diskTotal: 500, uptimeH: 2, procs: [], hist: []};
        return {ok: true}; };
      // lo que suena llega solo desde la compu
      jarvisMsg({k: 'np', v: {t: 'Enemy', a: 'Imagine Dragons', app: 'Spotify'}, at: Date.now()});
      renderWidgets(); r.widget = /Enemy/.test(document.getElementById('widgets').textContent);
      osOpen('compu'); await new Promise(z => setTimeout(z, 200));
      const pc = document.getElementById('pCompu');
      r.panel = !!pc.querySelector('#pcScr') && /Enemy/.test(pc.textContent) && /Programas/.test(pc.textContent);
      // tocar la pantalla: un toque es un clic donde tocaste
      compu.img = 'data:image/gif;base64,R0lGODlhAQABAIAAAP///wAAACwAAAAAAQABAAACAkQBADs='; compu.imgAt = Date.now(); renderCompu();
      const img = pc.querySelector('#pcScr img'); const b = img.getBoundingClientRect();
      const ev = (tp, x, y) => img.dispatchEvent(new PointerEvent(tp, {bubbles: true, clientX: x, clientY: y, pointerId: 1}));
      ev('pointerdown', b.left + b.width * .75, b.top + b.height * .25); document.dispatchEvent(new PointerEvent('pointerup', {clientX: b.left + b.width * .75, clientY: b.top + b.height * .25}));
      await new Promise(z => setTimeout(z, 450));
      const cl = env.find(m => m.a === 'pc_control');
      r.toque = !!cl && cl.x.op === 'click' && Math.abs(cl.x.x - .75) < .02 && Math.abs(cl.x.y - .25) < .02;
      // deslizar es la rueda
      ev('pointerdown', b.left + 50, b.top + 150); document.dispatchEvent(new PointerEvent('pointerup', {clientX: b.left + 50, clientY: b.top + 40}));
      await new Promise(z => setTimeout(z, 100));
      r.rueda = env.some(m => m.a === 'pc_control' && m.x.op === 'scroll' && m.x.x.cuanto !== 0 || (m.a === 'pc_control' && m.x.op === 'scroll'));
      // teclas, volumen, fondos, archivos
      document.querySelector('[data-pck="{ENTER}"]').click(); await new Promise(z => setTimeout(z, 50));
      r.teclas = env.some(m => m.a === 'pc_control' && m.x.op === 'keys' && m.x.text === '{ENTER}');
      await pcVol(40); r.vol = pcx.vol === 40;
      document.querySelector('[data-pctab="fondos"]').click(); await new Promise(z => setTimeout(z, 100));
      r.fondos = /Neon city/.test(pc.textContent);
      pc.querySelector('[data-pcfi="1"]').click(); await new Promise(z => setTimeout(z, 50));
      r.fondo = env.some(m => m.a === 'pc_fondo' && m.x.cual === '222');
      document.querySelector('[data-pctab="arch"]').click(); await new Promise(z => setTimeout(z, 50));
      await pcBuscar('tarea'); r.arch = /Tarea\.docx/.test(pc.textContent);
      pc.querySelector('[data-pcarch="0"]').click(); await new Promise(z => setTimeout(z, 50));
      r.abrir = env.some(m => m.a === 'pc_abrir_archivo' && /Tarea/.test(m.x.ruta));
      // el cerebro: lo simple va directo, sin pasar por el cerebro de la compu
      const l0 = window.llm; let v = 0;
      window.llm = async (msgs, onDelta) => { v++; const t = v === 1 ? 'Dale, le bajo. [[PC_VOLUMEN|20]] [[PC_MUSICA|siguiente]]' : 'Listo.'; onDelta(t); return t; };
      S.gemKey = 'x'; await brain('bajale a la compu y pasá el tema'); S.gemKey = ''; window.llm = l0;
      r.cerebro = env.some(m => m.a === 'pc_volumen' && m.x.modo === '20') && env.some(m => m.a === 'pc_media' && m.x.modo === 'siguiente') && v === 1;
      // una compu vieja: avisa, no se rompe
      window.pcSend = async m => ({ok: false, error: 'no_permitido'});
      await pcOrden('pc_fondos', {}, true); r.viejo = pcx.viejo === true && /versión vieja/.test(pc.textContent);
      pcx.viejo = false; compu.img = null; osClose();
      window.pcDev = d0; window.pcSend = s0; FSync.st.peers = p0;
      return r; }""")
    for k, nombre in [('widget', 'Casa: lo que suena en la compu, en el inicio'), ('panel', 'Casa: el panel de la compu se arma'), ('toque', 'Casa: tocar la pantalla es un clic justo ahí'),
                      ('rueda', 'Casa: deslizar es la rueda'), ('teclas', 'Casa: las teclas llegan a la compu'), ('vol', 'Casa: el volumen de la compu'),
                      ('fondos', 'Casa: la lista de fondos'), ('fondo', 'Casa: tocar un fondo lo pone'), ('arch', 'Casa: buscar archivos en la compu'),
                      ('abrir', 'Casa: tocar un archivo lo abre en la compu'), ('cerebro', 'Casa: lo simple de la compu va directo'), ('viejo', 'Casa: con una compu vieja avisa')]:
        ok(nombre, pcr.get(k), pcr)
    # Casa 8.3: el inicio es ella (la cara grande que habla) y las apps de vez en cuando en «Más»
    yo = await p.evaluate("""async () => { const r = {};
      osClose(); render(); await new Promise(z => setTimeout(z, 400));
      r.cara = !!document.querySelector('#hFace svg');
      r.frase = (document.getElementById('yoT').textContent || '').length > 10;
      emoSentir('boludo'); emoSentir('pelotudo'); emoSentir('forro'); render(); await new Promise(z => setTimeout(z, 400));
      r.enojada = /caliente|ofendida/.test(yoLineas().L[0]);
      emoPoner('tranquila', 0);
      r.masCerrado = !document.body.classList.contains('mas') && document.querySelectorAll('#gridMas [data-app]').length >= 6;
      document.querySelector('[data-mas]').click(); r.masAbre = document.body.classList.contains('mas');
      document.querySelector('#gridMas [data-app="icom"]').click(); await new Promise(z => setTimeout(z, 200));
      r.masApp = os.cur === 'icom' && !document.body.classList.contains('mas'); osClose();
      return r; }""")
    for k, nombre in [('cara', 'Casa: la cara grande en el inicio'), ('frase', 'Casa: ella dice algo en el inicio'), ('enojada', 'Casa: la frase sigue al ánimo'),
                      ('masCerrado', 'Casa: las apps de vez en cuando van en «Más»'), ('masAbre', 'Casa: «Más» abre la hoja'), ('masApp', 'Casa: tocar una app de «Más» la abre')]:
        ok(nombre, yo.get(k), yo)
    ok('Casa: sin errores de JS', not errs, errs[:3])
    await c.close()

    # Casa 8.5: FRIDAY en la Xbox (la misma Casa, con el joystick y sin cámara)
    c, p, errs = await abrir(b, 'panel.html?xbox=1', {'width': 1280, 'height': 720})
    xb = await p.evaluate(r"""async () => { const r = {};
      r.modo = XBOX && document.documentElement.classList.contains('xbox');
      const st=document.getElementById('setup'); if(st && !st.hidden){ document.dispatchEvent(new KeyboardEvent('keydown', {key:'ArrowDown', bubbles:true})); r.setup = !!document.activeElement && st.contains(document.activeElement); } else r.setup = true;
      try{ st.hidden=true; }catch(e){} const tp=document.getElementById('tap'); if(tp) tp.hidden=true;
      try{ stopTalk(); }catch(e){} osClose(); renderApps(); await new Promise(z=>setTimeout(z,200));
      r.sinCamara = !document.querySelector('#grid [data-app="cam"], #gridMas [data-app="cam"], #grid [data-app="llamar"], #gridMas [data-app="llamar"], #gridMas [data-app="guardia"]') && !!document.querySelector('[data-app="compu"]');
      document.querySelector('#grid [data-app="mus"]').focus();
      document.dispatchEvent(new KeyboardEvent('keydown', {key:'ArrowRight', bubbles:true}));
      r.derecha = document.activeElement && document.activeElement.dataset.app === 'cocina';
      xbElegir(); await new Promise(z=>setTimeout(z,300)); r.abre = os.cur === 'cocina';
      document.dispatchEvent(new KeyboardEvent('keydown', {key:'Escape', bubbles:true})); await new Promise(z=>setTimeout(z,300)); r.vuelve = !os.cur;
      r.ayuda = !!document.querySelector('.xbAyuda');
      return r; }""")
    for k, nombre in [('modo', 'Xbox: se prende el modo tele'), ('setup', 'Xbox: la cruceta anda en la bienvenida'), ('sinCamara', 'Xbox: sin lo que necesita cámara'),
                      ('derecha', 'Xbox: la cruceta pasa a la app de al lado'), ('abre', 'Xbox: A abre'), ('vuelve', 'Xbox: B vuelve'), ('ayuda', 'Xbox: la barrita de botones')]:
        ok(nombre, xb.get(k), xb)
    ok('Xbox: sin errores de JS', not errs, errs[:3])
    await c.close(); await b.close(); await pw.stop()

web = subprocess.Popen([sys.executable, '-m', 'http.server', str(PUERTO), '-d', RAIZ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
try: asyncio.run(main())
finally: web.kill()
print('\nTODO BIEN' if not mal else f'\n{len(mal)} problemas'); sys.exit(1 if mal else 0)
