# Americana de Pádel — Streamlit + Supabase

App compartida para 10 jugadores, 5 rondas y clasificación individual en directo.

## 1. Crear la base de datos
1. Crea un proyecto gratuito en https://supabase.com/
2. Abre **SQL Editor**.
3. Copia y ejecuta todo el archivo `supabase_setup.sql`.
4. En **Project Settings → API** copia el Project URL y la clave pública `anon` (o publishable key). No uses `service_role`.

## 2. Configurar Streamlit
Crea `.streamlit/secrets.toml` junto a `app.py`:

```toml
[supabase]
url = "https://TU-PROYECTO.supabase.co"
anon_key = "TU_CLAVE_PUBLICA_ANON"
```

## 3. Probar localmente

```bash
pip install -r requirements.txt
streamlit run app.py
```

## 4. Publicar y compartir
1. Sube `app.py`, `requirements.txt` y `supabase_setup.sql` a un repositorio GitHub.
2. Entra en https://share.streamlit.io/ y despliega la app desde ese repositorio.
3. En los ajustes avanzados de Streamlit Cloud, pega el contenido de `secrets.toml` en **Secrets**.
4. Comparte la URL pública con todos los jugadores.

## PIN de edición (opcional)
Para que solo quien tenga el PIN pueda editar marcadores, añade a `secrets.toml` (fuera de `[supabase]`):

```toml
edit_pin = "1234"
```
Sin PIN, la edición queda abierta. Todos pueden ver siempre la clasificación.

## Permisos
La política SQL permite que cualquier visitante anónimo lea, inserte, modifique y borre resultados, tal como se ha pedido. Cualquiera que tenga el enlace podrá cambiar los marcadores. Comparte el enlace solo con el grupo. La clave `service_role` nunca debe ponerse en la app.

## Formato
Los resultados se puntúan por juegos ganados por pareja. Cada jugador recibe los juegos de su pareja y la clasificación se ordena por GF y luego diferencia de juegos.
