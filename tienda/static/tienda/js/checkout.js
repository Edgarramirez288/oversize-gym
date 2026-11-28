// checkout.js

function renderizarTablaCheckout() {
    const cuerpo = document.getElementById('checkout-items');
    const totalEl = document.getElementById('checkout-total');
    const vacioEl = document.getElementById('checkout-vacio');
    const tablaEnv = document.getElementById('checkout-tabla-envoltura');
    if (!cuerpo || !totalEl) return;

    const items = window.obtenerCarrito ? window.obtenerCarrito() : [];
    cuerpo.innerHTML = '';

    if (items.length === 0) {
        if (tablaEnv) tablaEnv.style.display = 'none';
        if (vacioEl) vacioEl.style.display = 'block';
        totalEl.innerText = '0.00';
        return;
    }

    if (tablaEnv) tablaEnv.style.display = 'block';
    if (vacioEl) vacioEl.style.display = 'none';

    let total = 0;
    items.forEach((item, idx) => {
        const subtotal = item.precio * item.cantidad;
        total += subtotal;
        const fila = `
            <tr>
                <td>
                    <strong>${item.nombre}</strong>
                </td>
                <td>${item.talla}</td>
                <td>
                    <div class="cantidad-controles">
                        <button type="button" class="btn-cantidad" onclick="disminuirCantidad(${idx})">-</button>
                        <span class="cantidad-numero">${item.cantidad}</span>
                        <button type="button" class="btn-cantidad" onclick="aumentarCantidad(${idx})">+</button>
                    </div>
                </td>
                <td>$${subtotal.toFixed(2)} MXN</td>
                <td>
                    <button type="button" class="btn-eliminar-item" onclick="eliminarDelCarrito(${idx})">✕</button>
                </td>
            </tr>
        `;
        cuerpo.insertAdjacentHTML('beforeend', fila);
    });

    totalEl.innerText = total.toFixed(2);
}

document.addEventListener('DOMContentLoaded', () => {
    renderizarTablaCheckout();
    window.addEventListener('carritoActualizado', renderizarTablaCheckout);

    const form = document.getElementById('form-checkout');
    if (form) {
        form.addEventListener('submit', (e) => {
            const items = window.obtenerCarrito ? window.obtenerCarrito() : [];
            if (items.length === 0) {
                e.preventDefault();
                alert('Tu carrito está vacío. Agrega productos antes de confirmar.');
                return;
            }
            const hidden = document.getElementById('id_carrito_json');
            if (hidden) {
                hidden.value = JSON.stringify(
                    items.map(i => ({ id: i.id, talla: i.talla, cantidad: i.cantidad }))
                );
            }
        });
    }
});
