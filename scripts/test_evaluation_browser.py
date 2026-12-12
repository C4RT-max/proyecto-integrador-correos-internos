#!/usr/bin/env python3
"""Comprueba el asistente y su laboratorio; SIMULACIÓN, no evaluación humana."""
import json,os,pathlib,subprocess,sys,time,urllib.request
from playwright.sync_api import sync_playwright,expect
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=pathlib.Path(os.environ.get('EVALUATION_EVIDENCE_DIR',str(ROOT/'docs/evidencias/revision-interfaz-2026-12-11/simulacion')));OUT.mkdir(parents=True,exist_ok=True)
proc=subprocess.Popen([sys.executable,str(ROOT/'scripts/evaluation_lab.py'),'--simulation'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
 for _ in range(200):
  if proc.poll() is not None:raise RuntimeError('El laboratorio no inició')
  try:
   with urllib.request.urlopen('http://127.0.0.1:38081/state',timeout=1):break
  except Exception:time.sleep(.15)
 else:raise RuntimeError('Arranque agotado')
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'),headless=True)
  page=browser.new_page();page.goto('http://127.0.0.1:38081');expect(page.locator('#mode')).to_contain_text('SIMULACIÓN')
  # Check cross-origin writes, Host and CSRF before supplying any synthetic result.
  response=page.request.post('http://127.0.0.1:38081/begin',data='{}');assert response.status==403
  assert page.request.get('http://127.0.0.1:38081/state',headers={'Host':'evil.example'}).status==403
  page.locator('#consent').check();page.locator('#external').check();page.locator('#thresholds').check();page.get_by_text('Mostrar siguiente tarea',exact=True).click();page.get_by_text('Iniciar cronómetro',exact=True).click();expect(page.locator('#running')).to_be_visible()
  gui=browser.new_page();gui.goto('http://127.0.0.1:38080');gui.get_by_label('Usuario',exact=True).fill('p1@interna');gui.get_by_label('Contraseña',exact=True).fill('Laboratorio-2026!');gui.get_by_role('button',name='Iniciar sesión').click();expect(gui.get_by_text('Bienvenida',exact=True)).to_be_visible()
  page.get_by_text('Terminé',exact=True).click();page.locator('#score').select_option('4');page.locator('#success').check();page.locator('#validated').check();page.get_by_text('Guardar y continuar',exact=True).click();expect(page.locator('#setup')).to_be_visible()
  page.get_by_text('Mostrar siguiente tarea',exact=True).click();expect(page.locator('#taskname')).to_have_text('enviar');page.get_by_text('Iniciar cronómetro',exact=True).click();page.get_by_text('Desistir',exact=True).click();page.locator('#score').select_option('2');page.locator('#e-navegacion').fill('1');page.locator('#validated').check();page.get_by_text('Guardar y continuar',exact=True).click();expect(page.locator('#setup')).to_be_visible()
  data=page.request.get('http://127.0.0.1:38081/export.json').json();assert len(data['observations'])==2;assert data['observations'][1]['abandoned'] and not data['observations'][1]['success'];assert data['summary']['errores']==1
  assert 'SIMULACIÓN' in page.request.get('http://127.0.0.1:38081/export.csv').text()
  (OUT/'asistente-navegador.json').write_text(json.dumps(data,ensure_ascii=False,indent=2));page.screenshot(path=str(OUT/'asistente-simulacion.png'),full_page=True)
  browser.close()
 print('Asistente: arranque aislado, datos semilla, consentimiento, cronómetro, éxito, abandono, errores, CSV/JSON y seguridad comprobados. SIMULACIÓN — NO EVIDENCIA.')
finally:
 proc.terminate()
 try:proc.wait(timeout=15)
 except subprocess.TimeoutExpired:proc.kill();proc.wait()
