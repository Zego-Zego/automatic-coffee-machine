(() => {
  const cart = new Map();
  const cartItems = document.getElementById("cart-items");
  const cartCount = document.getElementById("cart-count");
  const cartTotal = document.getElementById("cart-total");
  const checkoutButton = document.getElementById("checkout-button");
  const toast = document.getElementById("toast");
  const modal = document.getElementById("customize-modal");
  const form = document.getElementById("customize-form");
  const sizeSelect = document.getElementById("drink-size");
  const tempSelect = document.getElementById("drink-temperature");
  const sugarSelect = document.getElementById("drink-sugar");
  const pricePreview = document.getElementById("customize-price");
  const money = n => "$" + Number(n).toFixed(2);
  const sizeSurcharge = { Small: 0, Medium: 0.75, Large: 1.50 };
  const sugarLevels = ["0%", "25%", "50%", "75%", "100%"];
  const optionsNode = document.getElementById("menu-options");
  let menuOptions = {};
  let selectedDrink = null;

  try { menuOptions = JSON.parse(optionsNode?.textContent || "{}"); } catch (_) { menuOptions = {}; }

  function notify(message) {
    if (!toast) return;
    toast.textContent = message;
    toast.classList.add("show");
    setTimeout(() => toast.classList.remove("show"), 2600);
  }
  function escapeHtml(text) {
    return String(text).replace(/[&<>"']/g, c => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;" }[c]));
  }
  function selectedPrice() {
    return Number(selectedDrink?.price || 0) + (sizeSurcharge[sizeSelect.value] || 0);
  }
  function updatePreview() {
    pricePreview.textContent = money(selectedPrice());
  }
  function fillSelect(select, values, defaultValue) {
    select.innerHTML = values.map(v => `<option value="${escapeHtml(v)}">${escapeHtml(v)}</option>`).join("");
    if (values.includes(defaultValue)) select.value = defaultValue;
  }
  function openCustomize(button) {
    selectedDrink = { id: Number(button.dataset.id), name: button.dataset.name, price: Number(button.dataset.price) };
    const opts = menuOptions[String(selectedDrink.id)] || {
      sizes: ["Small", "Medium", "Large"], temperatures: ["Hot"], sugar_levels: sugarLevels
    };
    document.getElementById("customize-title").textContent = selectedDrink.name;
    document.getElementById("customize-description").textContent = "Choose the options for your drink.";
    fillSelect(sizeSelect, opts.sizes, "Medium");
    fillSelect(tempSelect, opts.temperatures, opts.temperatures.includes("Hot") ? "Hot" : opts.temperatures[0]);
    fillSelect(sugarSelect, opts.sugar_levels || sugarLevels, "50%");
    modal.hidden = false;
    updatePreview();
  }
  function addCustomized(drink, size, temperature, sugarLevel) {
    const key = [drink.id, size, temperature, sugarLevel].join("|");
    const old = cart.get(key);
    const quantity = old ? old.quantity + 1 : 1;
    if (quantity > 10) return notify("Maximum quantity is 10 for each customization.");
    cart.set(key, {
      key, id: drink.id, name: drink.name, basePrice: drink.price,
      price: selectedPrice(), size, temperature, sugar_level: sugarLevel, quantity
    });
    render();
    notify(`${drink.name} added to your order.`);
  }
  function change(key, delta) {
    const item = cart.get(key);
    if (!item) return;
    item.quantity += delta;
    if (item.quantity <= 0) cart.delete(key);
    else if (item.quantity > 10) { item.quantity = 10; notify("Maximum quantity is 10 for each customization."); }
    render();
  }
  function render() {
    if (!cartItems) return;
    const items = [...cart.values()];
    const qty = items.reduce((sum, x) => sum + x.quantity, 0);
    const total = items.reduce((sum, x) => sum + x.price * x.quantity, 0);
    cartCount.textContent = qty;
    cartTotal.textContent = money(total);
    checkoutButton.disabled = !items.length;
    if (!items.length) {
      cartItems.innerHTML = '<div class="empty-cart"><span>🛍️</span><h3>Your cart is empty</h3><p>Add a drink to get started.</p></div>';
      return;
    }
    cartItems.innerHTML = items.map(item => `
      <div class="cart-item">
        <div class="cart-item-icon">☕</div>
        <div class="cart-item-details"><strong>${escapeHtml(item.name)}</strong>
          <span>${escapeHtml(item.size)} · ${escapeHtml(item.temperature)} · Sugar ${escapeHtml(item.sugar_level)}</span>
          <span>${money(item.price)} each</span>
          <div class="qty-controls"><button type="button" data-change="-1" data-key="${escapeHtml(item.key)}" aria-label="Decrease quantity">−</button><span>${item.quantity}</span><button type="button" data-change="1" data-key="${escapeHtml(item.key)}" aria-label="Increase quantity">+</button></div>
        </div><strong class="line-total">${money(item.price * item.quantity)}</strong>
      </div>`).join("");
  }
  document.querySelectorAll(".add-button").forEach(btn => btn.addEventListener("click", () => openCustomize(btn)));
  document.getElementById("modal-close")?.addEventListener("click", () => { modal.hidden = true; });
  modal?.addEventListener("click", e => { if (e.target === modal) modal.hidden = true; });
  sizeSelect?.addEventListener("change", updatePreview);
  form?.addEventListener("submit", e => {
    e.preventDefault();
    if (!selectedDrink) return;
    addCustomized(selectedDrink, sizeSelect.value, tempSelect.value, sugarSelect.value);
    modal.hidden = true;
  });
  cartItems?.addEventListener("click", e => {
    const btn = e.target.closest("button[data-change]");
    if (btn) change(btn.dataset.key, Number(btn.dataset.change));
  });
  checkoutButton?.addEventListener("click", async () => {
    checkoutButton.disabled = true;
    checkoutButton.textContent = "Creating order…";
    try {
      const response = await fetch("/checkout", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          items: [...cart.values()].map(x => ({
            drink_id: x.id, quantity: x.quantity, size: x.size,
            temperature: x.temperature, sugar_level: x.sugar_level
          })),
          payment_method: document.getElementById("payment-method").value
        })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Could not create order.");
      window.location.href = data.next_url;
    } catch (error) {
      notify(error.message || "Checkout failed. Please try again.");
      checkoutButton.disabled = false;
      checkoutButton.innerHTML = 'Continue to payment <span>→</span>';
    }
  });
})();