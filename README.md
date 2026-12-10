# python-skeleton

Plantilla de proyecto Python de **Workflow-NextGen**. Cada repositorio nuevo se crea a partir de ella
y hereda el pipeline de CI centralizado en [`Workflow-NextGen/pipelines`](https://github.com/Workflow-NextGen/pipelines).

## Qué incluye

```
.
├── .github/workflows/ci.yml   # llama al workflow reutilizable de `pipelines`
├── src/
│   ├── __init__.py
│   ├── main.py                # código de ejemplo
│   └── requirements.txt       # dependencias de la aplicación
├── tests/
│   └── test_main.py           # test de ejemplo (pytest)
├── run_tests.sh               # lo ejecuta el job `unit-tests`
├── setup.cfg                  # reglas de flake8 y configuración de pytest
└── .gitignore
```

## Qué comprueba el pipeline

El workflow `ci.yml` se ejecuta en cada Pull Request y en cada push a `main`.
La lógica vive en el repo `pipelines`, no aquí; este repo solo lo invoca.

| Job | Herramienta | Qué hace |
|---|---|---|
| `lint-pep8` | flake8 | Revisa el estilo del código (reglas en `setup.cfg`) |
| `sast-bandit` | bandit | Análisis estático de seguridad |
| `unit-tests` | pytest | Instala `src/requirements.txt` y ejecuta `run_tests.sh` |

## Guía: crear un proyecto nuevo a partir del skeleton

### 1. Crear el repositorio

**Opción A, desde la web**

1. Abre este repo y pulsa **Use this template → Create a new repository**.
2. Elige **Owner: Workflow-NextGen**, escribe el nombre y elige público o privado.
3. Pulsa **Create repository**.

**Opción B, desde la terminal con `gh`**

```bash
gh repo create Workflow-NextGen/mi-proyecto \
  --template Workflow-NextGen/python-skeleton \
  --public --clone
cd mi-proyecto
```

Usa `--private` si lo prefieres. Ten en cuenta que en el plan gratuito la protección de rama no
está disponible en repos privados (ver paso 4).

### 2. Adaptar el contenido

1. Renombra o sustituye `src/main.py` por tu código.
2. Añade tus dependencias a `src/requirements.txt`, con la versión fijada.
3. Sustituye `tests/test_main.py` por tus tests.
4. Actualiza este `README.md` con la descripción de tu proyecto.

### 3. Probar en local antes de subir

```bash
python -m pip install -r src/requirements.txt
python -m pip install flake8 bandit
python -m flake8
python -m bandit -r src
bash run_tests.sh
```

Si los tres pasan en local, lo normal es que pasen también en el pipeline.

### 4. Proteger la rama `main`

Para que el pipeline sea obligatorio y no un simple aviso, hay que activar la protección de rama.
Sin ella, cualquiera puede hacer `git push origin main` y saltarse las comprobaciones.

En **Settings → Branches → Add branch ruleset** (o *Branch protection rule*) sobre `main`:

- Activa **Require a pull request before merging**.
- Activa **Require status checks to pass** y selecciona los jobs del pipeline
  (`ci / lint-pep8`, `ci / sast-bandit`, `ci / unit-tests`).
  Los jobs solo aparecen en la lista después de que el workflow se haya ejecutado al menos una vez.
- Activa **Block force pushes**.

Desde la terminal también se puede hacer con `gh api`; consulta la documentación del repo `pipelines`.

### 5. Flujo de trabajo diario

```bash
git switch -c feature/mi-cambio
# ...cambios...
git add -A
git commit -m "feat: descripción del cambio"
git push -u origin feature/mi-cambio
gh pr create --fill
```

El pipeline se lanza solo en el Pull Request. Cuando los tres jobs salen en verde se puede hacer merge a `main`.

## Notas

- **Versión del pipeline:** `ci.yml` usa `@main`, así que recibe siempre la última versión del workflow central.
  Para fijarla, sustituye `@main` por un tag, por ejemplo `@v1`.
- **Si el pipeline falla por no encontrar `pipelines`:** comprueba que el repo
  `Workflow-NextGen/pipelines` existe y que es público, o que su acceso a Actions está habilitado
  para repos de la organización.
- No subas secretos al repositorio. Usa **Settings → Secrets and variables → Actions**.
