# Copy WhatsApp — cierre de ENIGMA

Acompaña al PDF `ENIGMA-Reporte-Tecnico-de-Cierre.pdf`. Mandar el PDF primero, el texto después
(o como caption), para que el archivo sea lo primero que ven.

No menciona nombres ni posiciones de nadie: el reporte muestra el leaderboard anonimizado a
propósito, y la gracia es que el 2º al 13º estaban empatados estadísticamente.

---

## Mensaje principal

```
🔌 *Se acabó ENIGMA. Y ahora sí les podemos decir qué estuvieron prediciendo.*

No era un dataset sintético. No era un juguete de clase.

Esa columna `target` era el *SAIDI mensual real del sistema eléctrico peruano*: las horas que un
cliente promedio de cada zona estuvo sin luz, mes a mes, de 2004 a 2024. Dato oficial de
OSINERGMIN, publicado por el Estado en la Plataforma Nacional de Datos Abiertos. Descargable por
cualquiera, ahora mismo, en CSV.

Durante cuatro días estuvieron craneando con apagones reales de un país real 🇵🇪

Les dejo el *reporte técnico de cierre* (6 páginas) con todo lo que no podíamos contar:

📍 De dónde salió cada archivo y qué le anonimizamos (y por qué)
📍 La escalera completa de baselines: qué daba cada nivel de esfuerzo
📍 *La trampa:* entrenar el GBM sobre el target crudo da 0.9563 — peor que predecir una
   constante. El mismo modelo sobre log1p da 0.8321. Y el crudo es el MEJOR de todos en RMSE.
   Las dos métricas ordenan al revés 🙃
📍 Por qué el 18% de zonas sin historia concentraba casi todo el margen para diferenciarse
📍 El modelo de referencia completo, en 10 líneas de código

Y los resultados, que están para presumir:

✅ *14 de 16* superaron el notebook de arranque
✅ *13 de 16* superaron el baseline fuerte
✅ *8 de 16 superaron el modelo con el que nosotros validamos que el reto tuviera solución*
🏆 El primer puesto nos ganó por 0.013

Un detalle que vale la pena que lean: del *2º al 13º puesto no hay diferencia estadísticamente
medible*. Doce equipos dentro de 0.011 de RMSLE, con un ruido de ~0.002. Los puestos 2 y 3 se
separan por 0.0003 — eso no es una posición, es la semilla del random.

O sea: si quedaste en ese pelotón, resolviste el problema. El orden lo decidió el azar tanto
como el modelo.

Gracias por competir 🙌 Los datos siguen ahí, públicos, y nadie tiene esto resuelto. Si alguien
se anima a seguirle, que lo tire por acá.
```

---

## Variante corta — para reenviar o segundo mensaje

```
🔌 Cierre de *ENIGMA*: el dataset era real.

Era el SAIDI del sistema eléctrico peruano — horas sin luz por zona, dato oficial de OSINERGMIN
publicado en datos abiertos del Estado. Estuvieron prediciendo apagones de verdad.

Reporte técnico de cierre (6 págs) adjunto: la trampa del logaritmo, por qué el 18% de zonas sin
historia era donde estaba el margen, y el modelo de referencia completo.

14 de 16 superaron el notebook de arranque y 8 superaron nuestro propio modelo 👏
```

---

### Notas de uso

- **No mandar el ranking con nombres por acá.** Ya está público en Kaggle para quien quiera
  mirarlo; el reporte lo muestra anonimizado a propósito para que la conversación sea sobre la
  franja de empate y no sobre quién quedó 11º.
- El dato de *"8 de 16 superaron el modelo del organizador"* es el mejor gancho para LinkedIn:
  dice que el reto era honesto y que el nivel fue alto, sin necesidad de inflar nada.
- Si alguien pregunta por la llave de anonimización (qué mes es `month=1`, dónde cae `t=1`), el
  reporte no la trae a propósito, para que el reto se pueda volver a usar en otra edición.
