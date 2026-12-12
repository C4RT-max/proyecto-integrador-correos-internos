"""Bloques académicos de la evaluación humana y las mejoras verificadas."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'docs/evidencias/usabilidad-2026-12-12'

def blocks():
    data=json.loads((D/'registros-humanos.json').read_text())
    stats=json.loads((D/'resultados-humanos.json').read_text())
    b=[]
    def add(kind,*args): b.append((kind,args))
    def text(s):add('text',s)
    def table(rows,widths):add('table',rows,widths)
    fmt=lambda n:f'{n:.2f}'.replace('.',',')
    add('page','7. Evaluación de usabilidad')
    add('sub','Metodología, consentimiento y anonimato')
    text('Tres personas externas al grupo realizaron siete tareas cada una: iniciar sesión, enviar, consultar recibidos, consultar enviados, leer, eliminar y cerrar sesión. El equipo confirmó que registró los tiempos, errores, ayuda y resultados durante la ejecución. Los registros individuales fueron proporcionados por el equipo y se consolidaron mediante un script; no proceden de una exportación del asistente ni de una simulación.')
    text('P1, P2 y P3 aceptaron participar y registrar sus resultados anónimamente. Se publican únicamente esos identificadores. Después de cada tarea se registró facilidad de 1 (muy difícil) a 5 (muy fácil); el cuestionario final contiene las opciones seleccionadas por cada participante.')
    add('sub','Resultados consolidados')
    g=stats['globales']
    table([['Indicador','Resultado'],['Participantes / observaciones','3 / 21'],['Tareas completadas','21/21 (100 %)'],['Tareas sin ayuda','17/21 ('+fmt(g['autonomia_porcentaje'])+' %)'],['Tareas con ayuda','4/21 (19,05 %)'],['Errores totales',str(g['errores'])],['Tiempo total',str(g['segundos'])+' s'],['Tiempo promedio / mediana',fmt(g['tiempo_promedio'])+' s / 20 s'],['Facilidad promedio / mediana',fmt(g['facilidad_promedio'])+'/5 / 4/5'],['Puntos obtenidos respecto del máximo','88/105 ('+fmt(g['porcentaje_puntuacion_posible'])+' %)'],['Valoraciones de 5/5','10/21 ('+fmt(g['porcentaje_notas_cinco'])+' %)']],[300,207])
    text('El 83,81 % corresponde a los puntos obtenidos respecto del máximo posible; no es el porcentaje de participantes satisfechos ni el de valoraciones máximas. Las estadísticas se recalculan a partir de las 21 observaciones.')
    for p in data['participantes']:
        add('page','7. Evaluación individual: '+p['id'])
        text('Consentimiento y registro anónimo confirmados. Primera evaluación humana, anterior a las mejoras descritas en este informe.')
        table([['Tarea','Tiempo (s)','Completada','Ayuda','Errores','Facilidad']]+[[r['tarea'],str(r['segundos']),'Sí','Sí' if r['ayuda'] else 'No',str(r['errores']),str(r['facilidad'])+'/5'] for r in p['observaciones']],[162,65,77,55,60,88])
        s=stats['por_persona'][p['id']]
        text(f"Total: {s['segundos']} s; promedio: {fmt(s['tiempo_promedio'])} s; sin ayuda: {s['sin_ayuda']}/7; errores: {s['errores']}; facilidad media: {fmt(s['facilidad_promedio'])}/5.")
        add('sub','Cuestionario: opciones seleccionadas')
        for q in p['cuestionario']:
            text(q['pregunta']+' '+q['respuesta'])
    add('page','7. Análisis por actividad y RNF-05')
    table([['Actividad','Media (s)','Mediana (s)','Errores','Facilidad','Sin ayuda']]+[[t,fmt(s['tiempo_promedio']),str(s['tiempo_mediana']),str(s['errores']),fmt(s['facilidad_promedio'])+'/5',str(s['sin_ayuda'])+'/3'] for t,s in stats['por_actividad'].items()],[167,65,75,55,75,70])
    text('Enviar y eliminar concentran siete de los nueve errores (77,78 %). Enviar registra el mayor tiempo medio (58,33 s) y cuatro errores; eliminar presenta la menor facilidad media (3/5), tres errores y ayuda en dos de tres personas. Consultar recibidos, leer y cerrar sesión no presentan errores registrados.')
    text('P2, que declaró usar computadora o correo casi nunca, necesitó ayuda en envío, enviados y eliminación. P1 y P3 declararon uso varias veces por semana. Estas diferencias describen la muestra; tres casos no permiten atribuir causalidad a la experiencia ni generalizar a todos los usuarios. La preferencia de P1 por el envío se conserva aunque esa tarea le tomó más tiempo que las demás.')
    add('sub','Comparación con el requisito y los indicadores')
    table([['Criterio','Resultado e interpretación'],['RNF-05, Fase 2, p. 4: opciones comprensibles para usuarios de prueba.','Evidencia parcial: todas las tareas se completaron, pero hubo ayuda y confusión terminológica. El requisito original no establece una nota numérica.'],['Indicador complementario: 21/21 tareas sin ayuda.','No alcanzado: 17/21 (80,95 %).'],['Indicador complementario: mediana de facilidad ≥ 4/5.','Alcanzado: 4/5.'],['Indicador complementario: cero bloqueos de teclado.','No evaluable en el estudio humano: no se registraron específicamente. El recorrido técnico por teclado es una evidencia distinta.']],[225,282])
    add('page','7. Mejoras derivadas de la evaluación')
    table([['Hallazgo','Cambio implementado','Evidencia técnica'],['P1, P2 y P3 seleccionaron «Eliminar copia propia» como expresión confusa.','Navegación, título y botones: «Eliminar mensaje». Explicación: solo se elimina de la cuenta del usuario; las demás copias se conservan.','Figura 49; recorrido de eliminación e independencia de copia.'],['P1 y P3 solicitaron instrucciones más claras; P2 señaló dificultad al enviar.','Instrucciones de destinatarios con ejemplo y separación por comas, asunto y adjuntos opcionales. Ayudas vinculadas a los campos mediante aria-describedby.','Figura 48; envío y validación de destinatario, adjuntos y errores.'],['P2 indicó que algunos textos eran pequeños y pidió letras más grandes.','Textos secundarios de marca y pie aumentan de 14 a 16 px. Nuevas ayudas de formulario a 16 px, sin cambiar la escala general.','Figuras 48 y 50; comprobación de ampliación al 200 %.']],[165,220,122])
    text('Las capturas anteriores muestran «Eliminar copia»; el cuestionario suministrado utiliza la opción «Eliminar copia propia». Se conserva esa respuesta como fue reportada. La corrección unifica ambos conceptos bajo «Eliminar mensaje», sin cambiar la eliminación independiente del servidor.')
    add('sub','Validación posterior de las mejoras')
    text('La regresión completa posterior aprobó compilación, vet, 19 pruebas Go, race, 4 pruebas de autenticación, 27 casos de integración, 12 casos HTTP, 15 casos de navegador y las pruebas unitarias y de navegador del instrumento de evaluación. Las nuevas capturas proceden de Chromium y servicios reales locales. Se conservaron las 47 capturas anteriores.')
    text('Las pruebas comprobaron inicio y cierre de sesión, envío, recibidos, enviados, lectura, descarga y eliminación, además de recuperación ante errores, controles de sesión y recorrido por teclado. Son comprobaciones técnicas; no constituyen una segunda evaluación humana ni demuestran que hayan disminuido los tiempos, errores o ayudas de los participantes.')
    add('sub','Conclusiones y alcance')
    text('El estudio identifica dificultades concretas y respalda los cambios de terminología, instrucciones y legibilidad. La finalización fue del 100 %, pero la autonomía no alcanzó el objetivo. Las mejoras están implementadas y verificadas técnicamente; su efecto sobre la facilidad y la autonomía requiere repetir las tareas afectadas con participantes.')
    text('Los datos se recibieron el 12/12/2026; no se confirmó la fecha exacta de las sesiones. Se dispone del número de errores, sin descripción individual de los incidentes; no se registraron específicamente bloqueos de teclado. No se han realizado mediciones humanas posteriores a los cambios.')
    return b

def write_markdown():
    lines=['# Evaluación de usabilidad con participantes externos','']
    for kind,args in blocks():
        if kind in ('page','sub'):lines+=['## '+args[0],'']
        elif kind=='text':lines+=[args[0],'']
        else:
            rows,_=args
            lines+=['| '+' | '.join(row)+' |' for row in rows[:1]]
            lines+=['| '+' | '.join(['---']*len(rows[0]))+' |']
            lines+=['| '+' | '.join(row)+' |' for row in rows[1:]];lines+=['']
    lines+=['## Reproducción y fuentes','', 'Registros: `evidencias/usabilidad-2026-12-12/registros-humanos.json`. Consolidación: `resultados-humanos.json` en la misma carpeta. Ejecutar `python3 scripts/summarize_usability.py` y después `python3 scripts/generate_gui_report.py` para regenerar los resultados y el informe. Las evidencias técnicas se encuentran en la subcarpeta `regresion/`.','']
    (ROOT/'docs/EVALUACION_USABILIDAD.md').write_text('\n'.join(lines))

if __name__=='__main__':write_markdown()
