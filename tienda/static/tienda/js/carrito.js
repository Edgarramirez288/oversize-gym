// carrito.js

let carrito = [];
try {
    const crudo = JSON.parse(localStorage.getItem('carritoOversize')) || [];
    if (Array.isArray(crudo)) {
        carrito = crudo.filter(item => item && item.id && item.talla && item.cantidad > 0);
    }
} catch (e) {
    carrito = [];
}

document.addEventListener('DOMContentLoaded', () => {
    const cartModalHTML = `
        <div id="cart-modal" class="modal">
            <div class="modal-contenido cart-contenido">
                <a href="#" id="cerrar-carrito" class="btn-cerrar">✕</a>
                <h2 style="text-align:center; margin-bottom: 1rem;">Tu Carrito</h2>
                <div id="cart-items" class="cart-items"></div>
                <div class="cart-total">
                    <strong>Total: </strong>$<span id="cart-total-price">0.00</span> MXN
                </div>
                <button id="btn-checkout" class="btn-enviar" style="margin-top:20px;">Proceder al Pago</button>
            </div>
        </div>
    `;
    document.body.insertAdjacentHTML('beforeend', cartModalHTML);

    actualizarContadorUI();
    renderizarCarrito();

    const btnAbrir = document.getElementById('abrir-carrito');
    const modalCarrito = document.getElementById('cart-modal');
    const btnCerrar = document.getElementById('cerrar-carrito');

    if (btnAbrir) {
        btnAbrir.addEventListener('click', (e) => {
            e.preventDefault();
            modalCarrito.style.display = 'flex';
            modalCarrito.style.animation = 'none';
            modalCarrito.offsetHeight;
            modalCarrito.style.animation = 'fadeIn 0.3s forwards';

            const contenido = modalCarrito.querySelector('.modal-contenido');
            contenido.style.animation = 'none';
            contenido.offsetHeight;
            contenido.style.animation = 'slideUp 0.3s forwards ease-out';
        });
    }

    if (btnCerrar) {
        btnCerrar.addEventListener('click', (e) => {
            e.preventDefault();
            modalCarrito.style.display = 'none';
        });
    }

    window.addEventListener('click', (e) => {
        if (e.target === modalCarrito) {
            modalCarrito.style.display = 'none';
        }
    });

    // Delegación para selector de tallas y botón agregar al carrito
    document.addEventListener('click', (e) => {
        const tallaBtn = e.target.closest('.talla-btn');
        if (tallaBtn) {
            const selector = tallaBtn.closest('.tallas-selector');
            if (selector) {
                selector.querySelectorAll('.talla-btn').forEach(b => b.classList.remove('sel'));
                tallaBtn.classList.add('sel');
            }
            return;
        }

        const btnAgregar = e.target.closest('.btn-agregar');
        if (btnAgregar) {
            const contenedor = btnAgregar.closest('.producto-compra');
            if (!contenedor) return;

            const id = parseInt(contenedor.dataset.id, 10);
            const nombre = contenedor.dataset.nombre;
            const precio = parseFloat(contenedor.dataset.precio);
            const imagen = contenedor.dataset.imagen;
            const tallaSel = contenedor.querySelector('.talla-btn.sel') || contenedor.querySelector('.talla-btn');
            const talla = tallaSel ? tallaSel.textContent.trim() : 'M';
            const inputCantidad = contenedor.querySelector('input[name="cantidad"]');
            let cantidad = inputCantidad ? parseInt(inputCantidad.value, 10) : 1;
            if (!Number.isFinite(cantidad) || cantidad < 1) cantidad = 1;
            if (cantidad > 20) cantidad = 20;

            agregarAlCarrito({ id, nombre, precio, imagen, talla, cantidad });

            const textoOriginal = btnAgregar.innerText;
            btnAgregar.innerText = 'Añadido';
            btnAgregar.style.backgroundColor = 'var(--accent-color)';
            btnAgregar.style.color = '#ffffff';

            setTimeout(() => {
                btnAgregar.innerText = textoOriginal;
                btnAgregar.style.backgroundColor = '';
                btnAgregar.style.color = '';
            }, 1200);
        }
    });

    document.getElementById('btn-checkout').addEventListener('click', () => {
        window.location.href = window.CARRITO_URL || '/carrito/';
    });
});

function agregarAlCarrito(producto) {
    const existente = carrito.find(
        item => item.id === producto.id && item.talla === producto.talla
    );
    if (existente) {
        existente.cantidad = Math.min(20, existente.cantidad + producto.cantidad);
    } else {
        carrito.push({ ...producto });
    }
    guardarCarrito();
}

function guardarCarrito() {
    localStorage.setItem('carritoOversize', JSON.stringify(carrito));
    actualizarContadorUI();
    renderizarCarrito();
    window.dispatchEvent(new CustomEvent('carritoActualizado'));
}

function actualizarContadorUI() {
    const contador = document.getElementById('contador-carrito');
    if (contador) {
        const totalItems = carrito.reduce((acc, item) => acc + item.cantidad, 0);
        contador.innerText = totalItems;
        contador.style.transform = 'scale(1.25)';
        setTimeout(() => {
            contador.style.transform = 'scale(1)';
        }, 200);
    }
}

function renderizarCarrito() {
    const contenedorItems = document.getElementById('cart-items');
    const totalPrecioEl = document.getElementById('cart-total-price');

    if (!contenedorItems || !totalPrecioEl) return;

    contenedorItems.innerHTML = '';
    let total = 0;

    if (carrito.length === 0) {
        contenedorItems.innerHTML = '<p style="color:var(--text-muted); text-align:center; margin: 2rem 0;">No hay productos en el carrito.</p>';
    } else {
        carrito.forEach((item, index) => {
            total += item.precio * item.cantidad;
            const itemHTML = `
                <div class="cart-item">
                    <img src="${item.imagen}" alt="${item.nombre}">
                    <div class="cart-item-info">
                        <h4>${item.nombre}</h4>
                        <span>Talla: ${item.talla}</span>
                        <div class="cantidad-controles">
                            <button type="button" class="btn-cantidad" onclick="disminuirCantidad(${index})">-</button>
                            <span class="cantidad-numero">${item.cantidad}</span>
                            <button type="button" class="btn-cantidad" onclick="aumentarCantidad(${index})">+</button>
                        </div>
                        <span class="precio-item-total">$${(item.precio * item.cantidad).toFixed(2)} MXN</span>
                    </div>
                    <button type="button" class="btn-eliminar-item" title="Eliminar" onclick="eliminarDelCarrito(${index})">✕</button>
                </div>
            `;
            contenedorItems.insertAdjacentHTML('beforeend', itemHTML);
        });
    }

    totalPrecioEl.innerText = total.toFixed(2);
}

window.obtenerCarrito = function () {
    return carrito;
};

window.eliminarDelCarrito = function (index) {
    carrito.splice(index, 1);
    guardarCarrito();
};

window.disminuirCantidad = function (index) {
    if (carrito[index].cantidad > 1) {
        carrito[index].cantidad -= 1;
    } else {
        carrito.splice(index, 1);
    }
    guardarCarrito();
};

window.aumentarCantidad = function (index) {
    if (carrito[index].cantidad < 20) {
        carrito[index].cantidad += 1;
        guardarCarrito();
    }
};
