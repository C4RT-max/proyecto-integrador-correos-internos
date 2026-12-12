#!/usr/bin/env python3
"""Recalcula resultados humanos sin imputar datos ni mezclar simulaciones."""
from pathlib import Path
import csv
import json
import statistics
ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / 'docs/evidencias/usabilidad-2026-12-12'

def summarize(rows):
    n = len(rows)
    return dict(observaciones=n, completadas=sum(r['completada'] for r in rows),
        sin_ayuda=sum(r['completada'] and not r['ayuda'] for r in rows),
        con_ayuda=sum(r['ayuda'] for r in rows),
        autonomia_porcentaje=100*sum(r['completada'] and not r['ayuda'] for r in rows)/n,
        errores=sum(r['errores'] for r in rows), segundos=sum(r['segundos'] for r in rows),
        tiempo_promedio=statistics.mean(r['segundos'] for r in rows),
        tiempo_mediana=statistics.median(r['segundos'] for r in rows),
        facilidad_promedio=statistics.mean(r['facilidad'] for r in rows),
        facilidad_mediana=statistics.median(r['facilidad'] for r in rows),
        porcentaje_puntuacion_posible=100*sum(r['facilidad'] for r in rows)/(5*n),
        porcentaje_notas_cinco=100*sum(r['facilidad']==5 for r in rows)/n)

def main():
    data=json.loads((DIRECTORY/'registros-humanos.json').read_text())
    persons=data['participantes']; rows=[]
    assert [p['id'] for p in persons]==['P1','P2','P3']
    for person in persons:
        assert person['externo'] and person['consentimiento'] and person['anonimato']
        assert len(person['observaciones'])==7 and len(person['cuestionario'])==7
        for row in person['observaciones']:
            assert row['segundos']>=0 and 1<=row['facilidad']<=5 and row['errores']>=0
            rows.append(dict(participante=person['id'],**row))
    assert len({(r['participante'],r['tarea']) for r in rows})==21
    totals=summarize(rows)
    assert (totals['completadas'],totals['sin_ayuda'],totals['errores'],totals['segundos'])==(21,17,9,558)
    result=dict(origen=data['origen'],globales=totals,
        por_persona={p['id']:summarize(p['observaciones']) for p in persons},
        por_actividad={t:summarize([r for r in rows if r['tarea']==t]) for t in dict.fromkeys(r['tarea'] for r in rows)},
        indicadores={'autonomia_100_por_ciento':False,'mediana_facilidad_4':True,'cero_bloqueos_teclado':'No evaluable: no se registró específicamente.'},
        conclusion='Las 21 tareas se completaron; 4 necesitaron ayuda. La mediana de facilidad alcanza 4/5, pero no se cumple el objetivo de autonomía total. No hay medición humana posterior a las mejoras.')
    (DIRECTORY/'resultados-humanos.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    with (DIRECTORY/'registros-humanos.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    print(json.dumps(totals,ensure_ascii=False))

if __name__=='__main__':main()
