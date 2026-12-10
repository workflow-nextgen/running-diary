# running-diary

Diario personal de running. Importa mis carreras grabadas con el **Apple Watch** (desde la exportación de Apple Health)
y las analiza: mapa, ritmo, pulso, parciales, récords personales y zonas. Es una app para **un único usuario**,
gratuita y con los datos en mi propio equipo.

> **Estado:** en planificación. Aún no hay funcionalidad; el código actual es el esqueleto inicial.
> Toda la definición está en [`docs/ESPECIFICACION.md`](docs/ESPECIFICACION.md).

## Qué hará

- Importar el `export.zip` de Apple Health y extraer solo las carreras, con su ruta y su pulso.
- Lista y detalle de carreras: mapa, gráficas de ritmo, altitud y pulso, y parciales por kilómetro.
- Resúmenes semanales, mensuales y anuales, mejores esfuerzos (1 km, 5 km, 10 km, media, maratón) y récords.
- Zonas de frecuencia cardiaca y, más adelante, carga de entrenamiento.
- Imagen del recorrido para compartir en historias de Instagram.

Queda fuera: multiusuario, funciones sociales, segmentos y grabación de GPS.

## Estructura

```
.
├── backend/                  # API en Python (FastAPI)
│   ├── src/                  # código de la aplicación
│   ├── tests/                # tests (con datos sintéticos)
│   ├── run_tests.sh          # lo ejecuta el CI
│   └── setup.cfg             # reglas de flake8 y pytest
├── docs/
│   └── ESPECIFICACION.md     # especificación funcional
├── .github/workflows/ci.yml  # CI: llama al workflow de Workflow-NextGen/pipelines
└── frontend/                 # (pendiente) interfaz en React + Vite
```

## Privacidad

Las rutas GPS y los datos de salud revelan dónde vivo y por dónde entreno. Por eso:

- **Los datos reales no se suben nunca al repositorio.** `.gitignore` excluye `data/`, los ZIP, los XML de Apple Health y
  los ficheros `.gpx`, `.fit` y `.tcx`.
- Los tests usan **únicamente datos sintéticos**, en `backend/tests/fixtures/`.
- No se guardan secretos en el repo: se usan variables de entorno.

## Desarrollo

Requiere Python 3.12.

```bash
cd backend
python -m pip install -r src/requirements.txt
python -m pip install flake8 bandit pytest
python -m flake8
python -m bandit -r . --exclude ./tests -s B101,B501
bash run_tests.sh
```

## Flujo de trabajo

`main` está protegida: no se admite push directo. Cada cambio va en una rama y se integra con un Pull Request
cuyo CI (`ci / lint-pep8`, `ci / sast-bandit`, `ci / unit-tests`) debe estar en verde.

```bash
git switch main && git pull
git switch -c feat/mi-cambio
# ...cambios...
git add -A
git commit -m "feat: descripcion del cambio"
git push -u origin feat/mi-cambio
gh pr create --fill
gh pr checks --watch
gh pr merge --squash --delete-branch
```

## Origen

Creado a partir de [`python-skeleton`](https://github.com/Workflow-NextGen/python-skeleton). El CI vive en
[`pipelines`](https://github.com/Workflow-NextGen/pipelines).
