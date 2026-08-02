import json
import os
import urllib.parse
from datetime import datetime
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


def enviar_alerta_whatsapp(producto_nombre, stock_actual, stock_minimo):
  phone = config.get("phone", "")
  apikey = config.get("apikey", "")
  if phone and apikey and apikey != "TU_API_KEY_CALLMEBOT":
    mensaje = (
        f"⚠️ *ALERTA DE STOCK - SUPER TIENDA ASHLY*\n\n"
        f"El producto *{producto_nombre}* ha alcanzado su límite crítico.\n"
        f"📉 Stock Actual: {stock_actual}\n"
        f"🛑 Stock Mínimo Configurado: {stock_minimo}"
    )
    url = f"https://api.callmebot.com/whatsapp.php?phone={phone}&text={urllib.parse.quote(mensaje)}&apikey={apikey}"
    try:
      requests.get(url, timeout=5)
    except Exception as e:
      print(f"Error enviando notificación por WhatsApp: {e}")


# ==================== MENÚ PRINCIPAL ====================
st.title("🛒 Super Tienda Ashly")

opcion = st.sidebar.radio(
    "Menú Principal",
    [
        "Punto de Venta 🛒",
        "Nuevo Producto ✨",
        "Inventario 📊",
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
      st.info(
          "Foto capturada con éxito. Puedes ingresar la información del"
          " producto a continuación."
      )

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
            "precio": precio,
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
            enviar_alerta_whatsapp(
                producto_sel.get("nombre", "Producto"),
                producto_sel["stock"],
                stock_minimo_val,
            )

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

# ----------------- 3. INVENTARIO -----------------
elif opcion == "Inventario 📊":
  st.subheader("📦 Estado del Inventario")
  if productos:
    st.dataframe(pd.DataFrame(productos), use_container_width=True)
  else:
    st.info("No hay productos registrados.")

# ----------------- 4. HISTORIAL DE TICKETS -----------------
elif opcion == "Historial de Tickets 📄":
  st.subheader("📄 Historial de Ventas")
  if not ventas:
    st.info("No hay registros de ventas aún.")
  else:
    for v in reversed(ventas):
      st.write(
          f"Ticket **{v.get('factura')}** - {v.get('nombre')} ("
          f" Cant: {v.get('cantidad')} | Total: ${v.get('total', 0):.2f})"
      )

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
      "Número de Teléfono (con código de país, ej: +50312345678)",
      value=config.get("phone", ""),
  )
  api_key_input = st.text_input(
      "API Key de CallMeBot", value=config.get("apikey", "")
  )

  if st.button("Guardar Configuración", type="primary"):
    config["phone"] = num_tel.strip()
    config["apikey"] = api_key_input.strip()
    guardar_datos(ARCHIVO_CONFIG, config)
    st.success("¡Configuración de WhatsApp guardada con éxito!")