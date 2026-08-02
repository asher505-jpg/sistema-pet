import json
import os
import urllib.parse
from datetime import datetime, timedelta
import pandas as pd
from PIL import Image
import requests
import streamlit as st

st.set_page_config(
    page_title="Super Tienda Ashly", page_icon="🛒", layout="centered"
)

ARCHIVO_PRODUCTOS = "productos.json"
ARCHIVO_VENTAS = "ventas.json"
ARCHIVO_CONFIG = "config.json"


# ==================== MANEJO DE CONFIGURACIÓN Y DATOS ====================
def cargar_datos(archivo, por_defecto):
  if os.path.exists(archivo):
    try:
      with open(archivo, "r", encoding="utf-8") as f:
        return json.load(f)
    except Exception:
      return por_defecto
  return por_defecto


def guardar_datos(archivo, datos):
  with open(archivo, "w", encoding="utf-8") as f:
    json.dump(datos, f, ensure_ascii=False, indent=4)


productos = cargar_datos(ARCHIVO_PRODUCTOS, [])
ventas = cargar_datos(ARCHIVO_VENTAS, [])
config = cargar_datos(
    ARCHIVO_CONFIG,
    {"phone": "+50312345678", "apikey": "TU_API_KEY_CALLMEBOT"},
)


def enviar_mensaje_whatsapp(mensaje):
  """Envía un mensaje personalizado por WhatsApp usando CallMeBot."""
  phone = config.get("phone", "")
  apikey = config.get("apikey", "")
  if phone and apikey and apikey != "TU_API_KEY_CALLMEBOT":
    url = f"https://api.callmebot.com/whatsapp.php?phone={phone}&text={urllib.parse.quote(mensaje)}&apikey={apikey}"
    try:
      requests.get(url, timeout=5)
    except Exception as e:
      print(f"Error enviando notificación por WhatsApp: {e}")


def verificar_vencimientos():
  """Revisa productos vencidos o por vencer en 3 días y manda alerta."""
  hoy = datetime.now().date()
  limite_alerta = hoy + timedelta(days=3)

  for p in productos:
    caducidad_str = p.get("caducidad", "")
    if caducidad_str:
      try:
        fecha_cad = datetime.strptime(caducidad_str, "%Y-%m-%d").date()
        if fecha_cad <= hoy:
          msg = (
              f"🚨 *PRODUCTO VENCIDO - SUPER TIENDA ASHLY*\n\n"
              f"El producto *{p.get('nombre')}* VENCIÓ el {caducidad_str}.\n"
              f"📦 Stock actual: {p.get('stock')}"
          )
          enviar_mensaje_whatsapp(msg)
        elif hoy < fecha_cad <= limite_alerta:
          msg = (
              f"⏳ *PRÓXIMO A VENCER - SUPER TIENDA ASHLY*\n\n"
              f"El producto *{p.get('nombre')}* vencerá pronto"
              f" ({caducidad_str}).\n"
              f"📦 Stock actual: {p.get('stock')}"
          )
          enviar_mensaje_whatsapp(msg)
      except ValueError:
        pass


# Verificar vencimientos al cargar la app
verificar_vencimientos()


# ==================== MENÚ PRINCIPAL ====================
st.title("🛒 Super Tienda Ashly")

opcion = st.sidebar.radio(
    "Menú Principal",
    [
        "Punto de Venta 🛒",
        "Nuevo Producto ✨",
        "Inventario / Editar 📊",
        "Historial de Tickets 📄",
        "Estadísticas y Más Vendidos 📈",
        "Configuración ⚙️",
    ],
)

# ----------------- 1. NUEVO PRODUCTO -----------------
if opcion == "Nuevo Producto ✨":
  st.subheader("📝 Registrar Nuevo Producto")

  with st.expander("📷 Usar Cámara del Celular"):
    foto = st.camera_input("Toma una foto al producto o empaque")
    if foto:
      st.info("Foto capturada con éxito.")

  codigo = st.text_input("Código de Producto / Código de Barras")
  nombre = st.text_input("Nombre del Producto")
  descripcion = st.text_input("Descripción")
  caducidad = st.date_input("Fecha de Caducidad")
  precio = st.number_input("Precio de Venta ($)", min_value=0.0, step=0.10)

  st.divider()
  st.markdown("#### 📦 Control de Inventario")
  stock = st.number_input("Stock Inicial", min_value=1, step=1)
  stock_minimo = st.number_input("Límite Mínimo de Alerta", min_value=1, value=3)

  if st.button("Guardar Producto", type="primary", use_container_width=True):
    if codigo and nombre and precio > 0:
      if any(p.get("codigo") == codigo for p in productos):
        st.error("Error: Este código ya existe.")
      else:
        nuevo = {
            "codigo": codigo,
            "nombre": nombre,
            "descripcion": descripcion,
            "caducidad": str(caducidad),
            "precio": float(precio),
            "stock": int(stock),
            "stock_minimo": int(stock_minimo),
        }
        productos.append(nuevo)
        guardar_datos(ARCHIVO_PRODUCTOS, productos)
        st.success("¡Producto guardado exitosamente!")
    else:
      st.warning("Completa los campos obligatorios.")

# ----------------- 2. PUNTO DE VENTA -----------------
elif opcion == "Punto de Venta 🛒":
  st.subheader("🛍️ Realizar Venta")

  if not productos:
    st.info("No hay productos registrados en el sistema.")
  else:
    opciones_prod = [
        f"{p.get('codigo', 'N/A')} - {p.get('nombre', 'Sin nombre')}"
        for p in productos
    ]

    prod_text = st.selectbox("Seleccionar producto:", opciones_prod)
    codigo_actual = prod_text.split(" - ")[0]
    producto_sel = next(
        (p for p in productos if p.get("codigo") == codigo_actual), None
    )

    if producto_sel:
      stock_disponible = producto_sel.get("stock", 0)
      precio_unitario = producto_sel.get("precio", 0.0)

      st.info(
          f"**Precio:** ${precio_unitario:.2f} | **Stock:** {stock_disponible}"
      )

      cant = st.number_input(
          "Cantidad a vender",
          min_value=1,
          max_value=max(1, stock_disponible),
          step=1,
      )
      total = cant * precio_unitario
      st.markdown(f"### **Total: ${total:.2f}**")

      pago = st.number_input("Efectivo recibido ($)", min_value=0.0, step=0.50)

      if st.button(
          "Confirmar Venta", type="primary", use_container_width=True
      ):
        if pago < total:
          st.error(f"Faltan ${(total - pago):.2f}")
        else:
          producto_sel["stock"] = stock_disponible - cant
          guardar_datos(ARCHIVO_PRODUCTOS, productos)

          stock_minimo_val = producto_sel.get("stock_minimo", 0)
          if producto_sel["stock"] <= stock_minimo_val:
            msg = (
                f"⚠️ *ALERTA DE STOCK MINIMO - SUPER TIENDA ASHLY*\n\n"
                f"El producto *{producto_sel.get('nombre')}* alcanzó el límite"
                f" crítico.\n📉 Stock Actual: {producto_sel['stock']}\n🛑 Stock"
                f" Mínimo: {stock_minimo_val}"
            )
            enviar_mensaje_whatsapp(msg)

          cambio = pago - total
          num_fac = f"FAC-{len(ventas) + 1:05d}"
          datos_v = {
              "factura": num_fac,
              "fecha": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
              "nombre": producto_sel.get("nombre", "Producto"),
              "cantidad": cant,
              "precio": precio_unitario,
              "total": total,
          }
          ventas.append(datos_v)
          guardar_datos(ARCHIVO_VENTAS, ventas)
          st.success(f"¡Venta completada! Cambio a entregar: ${cambio:.2f}")

# ----------------- 3. INVENTARIO, BUSCADOR, EDICIÓN Y ELIMINACIÓN -----------------
elif opcion == "Inventario / Editar 📊":
  st.subheader("📦 Inventario de Productos")

  if productos:
    # --- Buscador de Productos ---
    busqueda = st.text_input(
        "🔍 Buscar producto por nombre o código:", value=""
    )

    df_productos = pd.DataFrame(productos)
    columnas = [
        "codigo",
        "nombre",
        "stock",
        "precio",
        "stock_minimo",
        "caducidad",
        "descripcion",
    ]
    df_productos = df_productos.reindex(
        columns=[c for c in columnas if c in df_productos.columns]
    )

    # Filtrar datos si hay texto en la búsqueda
    if busqueda.strip():
      busqueda_clean = busqueda.strip().lower()
      df_mostrar = df_productos[
          df_productos["nombre"].astype(str).str.lower().str.contains(busqueda_clean)
          | df_productos["codigo"].astype(str).str.lower().str.contains(busqueda_clean)
      ]
    else:
      df_mostrar = df_productos

    st.caption(
        "💡 Haz doble clic en las celdas para editar precios, stock, límite o"
        " fechas de caducidad."
    )

    df_editado = st.data_editor(
        df_mostrar, use_container_width=True, key="editor_inv"
    )

    if st.button(
        "💾 Guardar Cambios Editados", type="primary", use_container_width=True
    ):
      # Actualizar los datos globales respetando las ediciones
      dict_editado = df_editado.to_dict(orient="records")
      if busqueda.strip():
        # Si se filtró, actualizar únicamente las filas modificadas
        mapa_editados = {p["codigo"]: p for p in dict_editado}
        for i, p in enumerate(productos):
          if p["codigo"] in mapa_editados:
            productos[i] = mapa_editados[p["codigo"]]
      else:
        productos = dict_editado

      guardar_datos(ARCHIVO_PRODUCTOS, productos)
      st.success("¡Inventario actualizado con éxito!")
      st.rerun()

    st.divider()

    # Sección de eliminación de producto
    with st.expander("🗑️ Eliminar Un Producto"):
      opciones_borrar = [
          f"{p.get('codigo')} - {p.get('nombre')}" for p in productos
      ]
      prod_a_borrar = st.selectbox(
          "Selecciona el producto a eliminar:", opciones_borrar
      )
      if st.button("❌ Eliminar Producto Seleccionado"):
        cod_del = prod_a_borrar.split(" - ")[0]
        productos = [p for p in productos if p.get("codigo") != cod_del]
        guardar_datos(ARCHIVO_PRODUCTOS, productos)
        st.success("¡Producto eliminado exitosamente!")
        st.rerun()
  else:
    st.info("No hay productos registrados.")

# ----------------- 4. HISTORIAL DE TICKETS Y LIMPIEZA -----------------
elif opcion == "Historial de Tickets 📄":
  st.subheader("📄 Historial de Ventas")

  if not ventas:
    st.info("No hay registros de ventas aún.")
  else:
    for v in reversed(ventas):
      st.write(
          f"Ticket **{v.get('factura')}** - {v.get('nombre')} (Cant:"
          f" {v.get('cantidad')} | Total: ${v.get('total', 0):.2f} | Fecha:"
          f" {v.get('fecha')})"
      )

    st.divider()

    col1, col2 = st.columns(2)

    with col1:
      with st.expander("🗑️ Borrar un Ticket"):
        lista_tickets = [v.get("factura") for v in ventas]
        ticket_sel = st.selectbox("Selecciona Ticket:", lista_tickets)
        if st.button("Borrar este Ticket"):
          ventas = [v for v in ventas if v.get("factura") != ticket_sel]
          guardar_datos(ARCHIVO_VENTAS, ventas)
          st.success("Ticket eliminado.")
          st.rerun()

    with col2:
      with st.expander("⚠️ Limpiar Todo el Historial"):
        st.warning("Esta acción borrará TODOS los tickets de venta.")
        if st.button("🔥 Borrar Todo el Historial"):
          ventas = []
          guardar_datos(ARCHIVO_VENTAS, ventas)
          st.success("Historial de ventas limpiado.")
          st.rerun()

# ----------------- 5. ESTADÍSTICAS -----------------
elif opcion == "Estadísticas y Más Vendidos 📈":
  st.subheader("📈 Reportes de Ventas")
  if ventas:
    df_ventas = pd.DataFrame(ventas)
    st.dataframe(df_ventas, use_container_width=True)
  else:
    st.info("No hay datos de ventas disponibles.")

# ----------------- 6. CONFIGURACIÓN DE WHATSAPP -----------------
elif opcion == "Configuración ⚙️":
  st.subheader("⚙️ Configuración de Alertas por WhatsApp")

  num_tel = st.text_input(
      "Número de Teléfono (ej: +50312345678)", value=config.get("phone", "")
  )
  api_key_input = st.text_input(
      "API Key de CallMeBot", value=config.get("apikey", "")
  )

  if st.button("Guardar Configuración", type="primary"):
    config["phone"] = num_tel.strip()
    config["apikey"] = api_key_input.strip()
    guardar_datos(ARCHIVO_CONFIG, config)
    st.success("¡Configuración guardada exitosamente!")