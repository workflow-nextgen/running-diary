# Diario de running personal: especificación funcional (borrador v0.1)

> Nombre de trabajo. Documento de planificación: aún no hay código ni repositorio.
> Lo marcado como **[verificar]** son suposiciones que hay que comprobar con datos reales o con la documentación vigente.

## 1. Resumen

App personal, para un único usuario, que guarda y analiza **mis carreras** grabadas con **Apple Watch**.
Sustituye las funciones de análisis de pago de Strava, sin su parte social, y con **coste cero**.

**Principio de diseño:** la app es un **analizador y archivo**, no un grabador. La grabación la hace el Apple Watch con la app Entrenamiento. La app importa, normaliza y analiza.

## 2. Decisiones tomadas

| Tema | Decisión |
|---|---|
| Deporte | Solo **running** al principio. Ciclismo más adelante, con un modelo de datos genérico para no rehacerlo |
| Dispositivo | **Apple Watch**. Pulso con el sensor óptico de la muñeca, sin banda de pecho ni potenciómetro |
| Histórico | Está en **Apple Health (Salud)**. Se importa desde su exportación |
| Uso diario | **Exportación manual** de Salud cada cierto tiempo. Sin apps de pago |
| Consulta | En casa y fuera de casa |
| Alojamiento | **En mi equipo** (sobremesa), que enciendo cuando haga falta |
| Acceso desde fuera | VPN personal o túnel con plan gratuito **[verificar condiciones vigentes]** |
| Coste | **0 €**, sin excepciones |
| Strava | **No se usa ni se depende de él** |
| Volumen real | **36 carreras** (19 con ruta). Pequeño: SQLite sobra y no hace falta optimizar series ni teselas |
| Potencia | El Apple Watch graba **potencia de carrera**, así que se aprovecha en las métricas |
| Única función social | Generar una **imagen del recorrido para historias de Instagram** |

## 3. Alcance

### MVP (Must)
1. Importar la exportación de Apple Health (`export.zip`) y extraer los entrenamientos de carrera con su ruta.
2. Guardar el fichero original y evitar duplicados al reimportar.
3. Lista de carreras con filtros.
4. Detalle de carrera: mapa, resumen, gráficas de ritmo, altitud y pulso, y parciales por kilómetro.
5. Resúmenes semanales, mensuales y anuales.
6. Mejores esfuerzos y récords personales (1 km, 1 milla, 5 km, 10 km, media, maratón).
7. Zonas de frecuencia cardiaca y tiempo en cada zona.
8. Acceso protegido con login.
9. Exportar todos mis datos.

### Should (v1.x, tras el MVP)
- Imagen de la ruta para historias de Instagram.
- Importar también ficheros sueltos GPX y FIT.
- Carga de entrenamiento estimada con el pulso, con curva de forma (CTL/ATL/TSB).
- Objetivos de distancia y de tiempo.
- Heatmap personal.
- Acceso desde fuera de casa.

### Could (v2 y posteriores)
- Tendencias: ritmo al mismo pulso, desacoplamiento aeróbico y VO2max estimado.
- Desgaste de zapatillas.
- Planificador de rutas con exportación GPX.
- Zonas de privacidad: ocultar el inicio y el final de las rutas.
- Ciclismo.

### Won't
Multiusuario, social (seguidores, kudos, clubes), segmentos y clasificaciones, grabación GPS en la app, app nativa propia y dependencia de la API de Strava.

## 4. Flujo de datos

**Histórico (una sola vez)**
1. En el iPhone: Salud → foto de perfil → *Exportar todos los datos de salud*.
2. Pasar el `export.zip` al sobremesa (AirDrop, iCloud Drive o cable).
3. Subirlo en la web de la app. Se procesa en segundo plano y muestra un resumen: importadas, duplicadas, fallidas.

**Uso periódico**
Repetir la misma exportación cada cierto tiempo. La deduplicación hace que solo se añadan las carreras nuevas. Es lento pero gratuito.

**Qué contiene la exportación (verificado con mi export real, 2026-12-10)**
- Un ZIP de ~30 MB que descomprimido pesa ~1 GB, con dos XML: el principal (~680 MB, con los entrenamientos y las muestras) y `export_cda.xml` (~309 MB, documento clínico, **se ignora**).
- El XML principal se localiza **por extensión y tamaño, no por nombre**: en mi export el nombre llega con un carácter mal codificado.
- `workout-routes/*.gpx`: 39 rutas. Cada `Workout` las referencia con `WorkoutRoute > FileReference path="/workout-routes/route_<fecha>_<hora>.gpx"`. La ruta lleva **barra inicial**, así que se busca por nombre de fichero.
- Cada `Workout` trae `WorkoutStatistics` (resumen) y `WorkoutEvent` (pausas y segmentos), y `WorkoutZoneGroup` en los más recientes.
- **El pulso no va en el GPX.** Hay ~237.000 `Record` de pulso sueltos, que hay que **cruzar por ventana de tiempo** con cada carrera.
- Mi histórico real: **36 carreras** (nov 2023 a dic 2026), de las que **19 tienen ruta GPS**. Comprobado con el parser: las 17 sin ruta son las 15 de Nike Run Club y 2 del Apple Watch. Las 2 de Strava sí tienen ruta. Tienen pulso 35 de las 36 (solo 1 carece de ruta y de pulso). Leer el ZIP de ~1 GB tarda ~21 s. Hay carreras muy cortas (la mínima, 0,02 km) que probablemente sean entrenamientos abortados: hace falta un umbral para descartarlas o marcarlas.
- Orígenes: Apple Watch (115 entrenamientos), Nike Run Club (15), Strava (2) y Hevy (1).
- Datos de carrera que graba el Apple Watch: potencia de carrera, velocidad, longitud de zancada, oscilación vertical y tiempo de contacto con el suelo. Estos tres últimos solo en 9 carreras.

## 5. Historias de usuario del MVP

**HU-1. Importar la exportación de Salud**
Como corredor quiero subir mi `export.zip` para traer mi histórico.
- Se procesa sin cargar el XML entero en memoria.
- Solo se importan los entrenamientos de carrera. El resto se ignora.
- Cada carrera conserva su ruta si existe, y se importa sin ella si no existe (en mi export, 17 de 36 carreras no tienen ruta).
- El pulso de cada carrera se obtiene cruzando los registros de pulso con su ventana de tiempo.
- El XML principal se localiza por extensión y tamaño, no por nombre. Las rutas se buscan por nombre de fichero.
- Se ignora `export_cda.xml` y se descarta cualquier dato que no sea de carrera.
- Se ve el progreso y un resumen final.
- Reimportar el mismo ZIP no genera duplicados.
- Un fichero corrupto da un error claro y no rompe la app.

**HU-2. Lista de carreras**
- Lista paginada, de más reciente a más antigua.
- Filtros por rango de fechas y por distancia, y búsqueda por nombre.
- Carga en menos de 1 s con 500 carreras (hoy hay 36).

**HU-3. Detalle de una carrera**
- Mapa con la ruta y resumen: distancia, tiempo, ritmo medio, desnivel y pulso medio y máximo.
- Gráficas de ritmo, altitud y pulso sincronizadas con el mapa.
- Tabla de parciales por kilómetro.
- Una carrera sin ruta (cinta) se muestra sin mapa y sin error.

**HU-4. Resúmenes periódicos**
- Vista semanal, mensual y anual con totales y comparación con el periodo anterior.
- Las cifras coinciden con la suma de las carreras filtradas.

**HU-5. Mejores esfuerzos y récords**
- Para cada distancia estándar, el mejor tiempo con su fecha y un enlace a la carrera.
- Una carrera más corta que la distancia no genera esfuerzo para ella.
- Los cálculos tienen tests con ficheros de referencia.

**HU-6. Zonas de frecuencia cardiaca**
- Configuro la FC máxima y las zonas, a mano o con una fórmula.
- Cada carrera muestra el tiempo en cada zona.
- Cambiar las zonas recalcula las carreras afectadas.

**HU-7. Acceso protegido**
- Sin sesión, la API responde 401.
- Las credenciales no están en el repositorio.

**HU-8. Exportar mis datos**
- Descargo un ZIP con los originales y un CSV de carreras.

**HU-9 (Should). Imagen para Instagram**
- Desde una carrera genero una imagen con la línea de la ruta y mis datos, sobre fondo transparente o liso.
- Se comparte desde el iPhone con la hoja de compartir.
- No usa teselas de mapa, para evitar problemas de licencia.

## 6. Modelo de datos (principales entidades)

- **Settings**, una sola fila: FC máxima, FC en reposo, zonas, peso y unidades.
- **Import**: origen, hash, fecha, estado y errores.
- **Activity**: deporte (`run` por ahora, enum extensible), inicio en UTC y zona horaria, duración, duración en movimiento, distancia, desnivel, pulso medio y máximo, `source_uid` para deduplicar y `metrics_version`.
- **ActivityStream**: series por muestra (tiempo, lat, lon, altitud, pulso, potencia y velocidad si existen), una por carrera. Con ~36 carreras bastan columnas comprimidas en SQLite, sin ficheros aparte.
- **Split**: parciales por kilómetro.
- **BestEffort** y **PersonalRecord**: derivados, regenerables.
- **DailyLoad** (Should): carga diaria, CTL, ATL y TSB.
- **Goal** (Should).

Todo lo derivado se puede regenerar desde los ficheros originales, que son la fuente de verdad.

## 7. Arquitectura

- **Backend:** Python + FastAPI. **Base de datos:** SQLite. **Originales:** carpeta de ficheros inmutables.
- **Frontend:** React + Vite + TypeScript, con mapas (MapLibre o Leaflet) y una librería de gráficas.
- **Tareas largas** (importar un ZIP grande): en segundo plano dentro del propio backend. Sin Redis ni Celery.
- **Despliegue:** Docker Compose en el sobremesa.
- **Acceso desde fuera:** VPN personal (por ejemplo Tailscale) o túnel (por ejemplo Cloudflare Tunnel) **[verificar condiciones gratuitas vigentes]**. El sobremesa debe estar encendido.
- **Mapas base:** respetar la política de uso de las teselas. Las públicas de OpenStreetMap no están pensadas para uso intensivo **[verificar]**.
- **Repositorio:** un solo monorepo creado desde `python-skeleton`, con `backend/` y `frontend/`. El CI de `Workflow-NextGen/pipelines` cubre el backend. El frontend necesitará su propio workflow.

## 8. Métricas

- **Ritmo y velocidad:** sobre tiempo en movimiento, con suavizado.
- **Desnivel:** acumulado con umbral. Habrá diferencias con otras plataformas, y es esperable.
- **Mejores esfuerzos:** ventana deslizante de dos punteros sobre la distancia acumulada, con interpolación.
- **Zonas de FC:** tiempo acumulado por zona.
- **Potencia de carrera (Should):** el Apple Watch la graba. Se muestra su evolución y la media por carrera. Es una estimación del reloj y no es comparable con la de otros dispositivos.
- **Carga de entrenamiento (Should):** estimación propia basada en el pulso (TRIMP o hrTSS), con CTL de 42 días, ATL de 7 días y TSB = CTL − ATL. No equivale al «Relative Effort» de Strava, y se documentará así.
- Cada carrera guarda `metrics_version` para recalcular al cambiar fórmulas.

## 9. Privacidad y seguridad

- Los datos de ubicación y salud **no salen de mi equipo**. `data/` queda fuera del repo.
- Los tests usan rutas **sintéticas**. Nunca ficheros reales, porque revelan mi casa y mis rutas.
- Un solo usuario con contraseña robusta (argon2 o bcrypt) y cookie `HttpOnly`, `Secure` y `SameSite`.
- Acceso desde fuera solo por VPN o túnel, sin abrir puertos al exterior.
- Los secretos van en variables de entorno.
- Copia de seguridad periódica de la BD y de los originales, y probar la restauración.
- Tras importar, descartar de la exportación de Salud lo que no se use.

## 10. Riesgos y preguntas abiertas

| Riesgo | Mitigación |
|---|---|
| La exportación de Salud es enorme y lenta | Streaming, segundo plano y uso poco frecuente |
| La estructura real del `export.zip` difiere de lo supuesto | **Resuelto en la fase 0:** estructura verificada con mi export (sección 4) |
| 17 de 36 carreras no tienen ruta (15 de Nike Run Club y 2 del Apple Watch) | Importarlas sin mapa. Comprobado: 35 de 36 tienen pulso |
| El pulso no va en el GPX y hay que cruzarlo por tiempo | Cubrirlo con tests sobre una carrera real anonimizada o sintética |
| El ZIP con mis datos reales está en la carpeta del proyecto | Excluirlo del repo con `.gitignore` antes del primer commit |
| Diferencias de métricas con Strava o con el reloj | Documentarlo y versionar las métricas |
| El pulso de muñeca es menos exacto que una banda | Aceptarlo y reflejarlo en la documentación de la carga |
| El sobremesa apagado impide consultar fuera | Asumido: se enciende cuando haga falta |
| Cambios en los planes gratuitos de VPN o túnel | Alternativa: consultar solo en red local |
| Reinventar algo que ya existe | Probar antes uno o dos proyectos open source |

**Preguntas abiertas**
1. ¿Cuántas carreras hay en Salud y desde cuándo? Define el volumen real.
2. ¿Qué nombre tendrá el proyecto?
3. ¿Repositorio público o privado? Con datos personales fuera del repo ambos son posibles, pero el plan gratuito limita la protección de rama en privados.
4. ¿Las zonas de FC se definirán por fórmula o con un valor medido?

## 11. Hoja de ruta

| Fase | Contenido | Entregable comprobable |
|---|---|---|
| **0. Investigación** | Exportar Salud, inspeccionar el ZIP real y probar uno o dos proyectos open source | Nota con la estructura real y decisión de construir o reutilizar |
| **1. Núcleo** | Importador, modelo, almacenamiento, deduplicación, tests | Importo mi export y las carreras coinciden con el reloj dentro de una tolerancia |
| **2. Visualización** | Lista, detalle, mapa y gráficas | Veo mis carreras con ruta y gráficas |
| **3. Analítica** | Resúmenes, mejores esfuerzos y zonas | Mis récords coinciden con los que conozco |
| **4. Acceso** | Login, exportación y acceso desde fuera | Consulto desde el iPhone fuera de casa |
| **5. Extras** | Imagen de Instagram, carga de entrenamiento, heatmap y objetivos | Una historia de Instagram generada desde la app |

## 12. Siguientes pasos

1. ~~Exportar Salud y revisar la estructura real del ZIP (fase 0).~~ Hecho el 2026-12-10.
2. Probar uno o dos proyectos open source con ese export (pendiente).
3. Decidir el nombre y crear el repo desde `python-skeleton`, con `.gitignore` que excluya el ZIP y `data/`.
