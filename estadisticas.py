import tkinter as tk
from tkinter import messagebox
from tkinter import ttk
import sqlite3

# --- 1. CONFIGURACIÓN DE LA BASE DE DATOS ---
def conectar_bd():
    conexion = sqlite3.connect("registro_veterinaria.db")
    cursor = conexion.cursor()
    # Activar el soporte de llaves foráneas en SQLite (para relacionar tablas)
    cursor.execute("PRAGMA foreign_keys = ON;")
    
    # Tabla de Usuarios (Dueños)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            telefono TEXT,
            ciudad TEXT
        )
    """)
    
    # Tabla de Mascotas (Vinculada al ID del usuario)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS mascotas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre_mascota TEXT NOT NULL,
            raza TEXT,
            edad TEXT,
            alergias TEXT,
            usuario_id INTEGER,
            FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
        )
    """)
    conexion.commit()
    conexion.close()

# Variable global para saber qué usuario está seleccionado actualmente
usuario_seleccionado_id = None

# --- 2. FUNCIONES DE USUARIOS ---
def mostrar_usuarios():
    for fila in tabla_usuarios.get_children():
        tabla_usuarios.delete(fila)
    
    conexion = sqlite3.connect("registro_veterinaria.db")
    cursor = conexion.cursor()
    cursor.execute("SELECT * FROM usuarios")
    for u in cursor.fetchall():
        tabla_usuarios.insert("", tk.END, values=u)
    conexion.close()

def guardar_usuario():
    nombre = ent_u_nombre.get().strip()
    telefono = ent_u_telefono.get().strip()
    ciudad = ent_u_ciudad.get().strip()
    
    if not nombre:
        messagebox.showwarning("Campo vacío", "El nombre del usuario es obligatorio.")
        return
        
    conexion = sqlite3.connect("registro_veterinaria.db")
    cursor = conexion.cursor()
    cursor.execute("INSERT INTO usuarios (nombre, telefono, ciudad) VALUES (?, ?, ?)", (nombre, telefono, ciudad))
    conexion.commit()
    conexion.close()
    
    messagebox.showinfo("Éxito", "Usuario registrado correctamente.")
    limpiar_usuario()
    mostrar_usuarios()

def seleccionar_usuario(event):
    global usuario_seleccionado_id
    item = tabla_usuarios.focus()
    if not item: return
    
    valores = tabla_usuarios.item(item, 'values')
    usuario_seleccionado_id = valores[0]
    
    # Cambiar texto de estado para saber a quién le agregamos la mascota
    lbl_status.config(text=f"Dueño: {valores[1]} (ID: {usuario_seleccionado_id})", fg="green")
    
    # Cargar las mascotas del usuario seleccionado
    mostrar_mascotas_del_usuario()

def limpiar_usuario():
    global usuario_seleccionado_id
    usuario_seleccionado_id = None
    lbl_status.config(text="Ninguno seleccionado", fg="red")
    ent_u_nombre.delete(0, tk.END)
    ent_u_telefono.delete(0, tk.END)
    ent_u_ciudad.delete(0, tk.END)
    # Limpiar tabla de mascotas
    for fila in tabla_mascotas.get_children():
        tabla_mascotas.delete(fila)

# --- 3. FUNCIONES DE MASCOTAS ---
def mostrar_mascotas_del_usuario():
    for fila in tabla_mascotas.get_children():
        tabla_mascotas.delete(fila)
        
    if usuario_seleccionado_id is None: return
    
    conexion = sqlite3.connect("registro_veterinaria.db")
    cursor = conexion.cursor()
    cursor.execute("SELECT id, nombre_mascota, raza, edad, alergias FROM mascotas WHERE usuario_id = ?", (usuario_seleccionado_id,))
    for m in cursor.fetchall():
        tabla_mascotas.insert("", tk.END, values=m)
    conexion.close()

def guardar_mascota():
    if usuario_seleccionado_id is None:
        messagebox.showwarning("Sin dueño", "Por favor, selecciona un usuario de la tabla izquierda primero.")
        return
        
    nombre_m = ent_m_nombre.get().strip()
    raza = ent_m_raza.get().strip()
    edad = ent_m_edad.get().strip()
    alergias = ent_m_alergias.get().strip()
    
    if not nombre_m:
        messagebox.showwarning("Campo vacío", "El nombre de la mascota es obligatorio.")
        return
        
    conexion = sqlite3.connect("registro_veterinaria.db")
    cursor = conexion.cursor()
    cursor.execute("""
        INSERT INTO mascotas (nombre_mascota, raza, edad, alergias, usuario_id) 
        VALUES (?, ?, ?, ?, ?)
    """, (nombre_m, raza, edad, allergies, usuario_seleccionado_id) if 'allergies' in locals() else (nombre_m, raza, edad, alergias, usuario_seleccionado_id))
    conexion.commit()
    conexion.close()
    
    messagebox.showinfo("Éxito", f"Mascota registrada a nombre del usuario actual.")
    limpiar_mascota()
    mostrar_mascotas_del_usuario()

def limpiar_mascota():
    ent_m_nombre.delete(0, tk.END)
    ent_m_raza.delete(0, tk.END)
    ent_m_edad.delete(0, tk.END)
    ent_m_alergias.delete(0, tk.END)


# --- 4. DISEÑO DE LA INTERFAZ GRÁFICA ---
ventana = tk.Tk()
ventana.title("Registro Relacional: Usuarios y Mascotas")
ventana.geometry("1000x550")

conectar_bd()

# --- COLUMNA IZQUIERDA: SECCIÓN DE USUARIOS ---
frame_izquierda = tk.Frame(ventana, padx=10, pady=10)
frame_izquierda.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

tk.Label(frame_izquierda, text="REGISTRO DE DUEÑOS (USUARIOS)", font=("Arial", 11, "bold")).pack(pady=5)

form_u = tk.LabelFrame(frame_izquierda, text=" Datos del Usuario ")
form_u.pack(fill=tk.X, pady=5, padx=5)

tk.Label(form_u, text="Nombre:").grid(row=0, column=0, sticky="w", padx=5, pady=3)
ent_u_nombre = tk.Entry(form_u, width=25)
ent_u_nombre.grid(row=0, column=1, padx=5, pady=3)

tk.Label(form_u, text="Teléfono:").grid(row=1, column=0, sticky="w", padx=5, pady=3)
ent_u_telefono = tk.Entry(form_u, width=25)
ent_u_telefono.grid(row=1, column=1, padx=5, pady=3)

tk.Label(form_u, text="Ciudad:").grid(row=2, column=0, sticky="w", padx=5, pady=3)
ent_u_ciudad = tk.Entry(form_u, width=25)
ent_u_ciudad.grid(row=2, column=1, padx=5, pady=3)

btn_u_guardar = tk.Button(form_u, text="Guardar Usuario", command=guardar_usuario, bg="#008CBA", fg="white")
btn_u_guardar.grid(row=3, column=0, columnspan=2, pady=10)

# Tabla de Usuarios
tabla_usuarios = ttk.Treeview(frame_izquierda, columns=("ID", "Nombre", "Teléfono", "Ciudad"), show="headings", height=10)
tabla_usuarios.heading("ID", text="ID")
tabla_usuarios.heading("Nombre", text="Nombre")
tabla_usuarios.heading("Teléfono", text="Teléfono")
tabla_usuarios.heading("Ciudad", text="Ciudad")
tabla_usuarios.column("ID", width=40, anchor="center")
tabla_usuarios.pack(fill=tk.BOTH, expand=True, pady=5)
tabla_usuarios.bind("<<TreeviewSelect>>", seleccionar_usuario)


# --- COLUMNA DERECHA: SECCIÓN DE MASCOTAS ---
frame_derecha = tk.Frame(ventana, padx=10, pady=10)
frame_derecha.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

tk.Label(frame_derecha, text="REGISTRO DE MASCOTAS", font=("Arial", 11, "bold")).pack(pady=5)

# Barra de estado que indica a qué usuario se le asignará la mascota
frame_status = tk.Frame(frame_derecha)
frame_status.pack(fill=tk.X, pady=2)
tk.Label(frame_status, text="Asignar a -> ", font=("Arial", 10, "bold")).pack(side=tk.LEFT)
lbl_status = tk.Label(frame_status, text="Ninguno seleccionado", font=("Arial", 10, "bold"), fg="red")
lbl_status.pack(side=tk.LEFT)

form_m = tk.LabelFrame(frame_derecha, text=" Datos de la Mascota ")
form_m.pack(fill=tk.X, pady=5, padx=5)

tk.Label(form_m, text="Nombre Mascota:").grid(row=0, column=0, sticky="w", padx=5, pady=3)
ent_m_nombre = tk.Entry(form_m, width=25)
ent_m_nombre.grid(row=0, column=1, padx=5, pady=3)

tk.Label(form_m, text="Raza:").grid(row=1, column=0, sticky="w", padx=5, pady=3)
ent_m_raza = tk.Entry(form_m, width=25)
ent_m_raza.grid(row=1, column=1, padx=5, pady=3)

tk.Label(form_m, text="Edad:").grid(row=2, column=0, sticky="w", padx=5, pady=3)
ent_m_edad = tk.Entry(form_m, width=25)
ent_m_edad.grid(row=2, column=1, padx=5, pady=3)

tk.Label(form_m, text="Alergias:").grid(row=3, column=0, sticky="w", padx=5, pady=3)
ent_m_alergias = tk.Entry(form_m, width=25)
ent_m_alergias.grid(row=3, column=1, padx=5, pady=3)

btn_m_guardar = tk.Button(form_m, text="Agregar Mascota a este Dueño", command=guardar_mascota, bg="#4CAF50", fg="white")
btn_m_guardar.grid(row=4, column=0, columnspan=2, pady=10)

# Tabla de Mascotas
tabla_mascotas = ttk.Treeview(frame_derecha, columns=("ID", "Nombre", "Raza", "Edad", "Alergias"), show="headings", height=10)
tabla_mascotas.heading("ID", text="ID")
tabla_mascotas.heading("Nombre", text="Mascota")
tabla_mascotas.heading("Raza", text="Raza")
tabla_mascotas.heading("Edad", text="Edad")
tabla_mascotas.heading("Alergias", text="Alergias")
tabla_mascotas.column("ID", width=40, anchor="center")
tabla_mascotas.pack(fill=tk.BOTH, expand=True, pady=5)

# Cargar usuarios al encender la app
mostrar_usuarios()

ventana.mainloop()