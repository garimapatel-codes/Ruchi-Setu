
import { useState } from "react";
import SellerLayout from "../components/SellerLayout";

// Temporary product data for frontend testing.
const products = [
  {
    id: 1,
    name: "Homemade Mango Pickle",
    packSize: "250 g",
    mrp: 150,
  },
  {
    id: 2,
    name: "Lemon Pickle",
    packSize: "250 g",
    mrp: 160,
  },
  {
    id: 3,
    name: "Mixed Vegetable Pickle",
    packSize: "250 g",
    mrp: 180,
  },
  {
    id: 4,
    name: "Garlic Pickle",
    packSize: "200 g",
    mrp: 120,
  },
];

const initialOrders = [
  {
    id: "RS1024",
    customer: "Ananya Sharma",
    phone: "9876543210",
    date: "04 Dec 2026",
    amount: 450,
    status: "Pending",
    items: [
      {
        product: "Homemade Mango Pickle",
        packSize: "250 g",
        quantity: 2,
        mrp: 150,
        salePrice: 150,
      },
      {
        product: "Lemon Pickle",
        packSize: "250 g",
        quantity: 1,
        mrp: 160,
        salePrice: 150,
      },
    ],
  },
  {
    id: "RS1023",
    customer: "Rahul Mehta",
    phone: "9876543211",
    date: "03 Dec 2026",
    amount: 320,
    status: "Confirmed",
    items: [
      {
        product: "Lemon Pickle",
        packSize: "250 g",
        quantity: 2,
        mrp: 160,
        salePrice: 160,
      },
    ],
  },
  {
    id: "RS1022",
    customer: "Priya Nair",
    phone: "9876543212",
    date: "02 Dec 2026",
    amount: 180,
    status: "Delivered",
    items: [
      {
        product: "Mixed Vegetable Pickle",
        packSize: "250 g",
        quantity: 1,
        mrp: 180,
        salePrice: 180,
      },
    ],
  },
  {
    id: "RS1021",
    customer: "Arjun Rao",
    phone: "9876543213",
    date: "01 Dec 2026",
    amount: 240,
    status: "Cancelled",
    items: [
      {
        product: "Garlic Pickle",
        packSize: "200 g",
        quantity: 2,
        mrp: 120,
        salePrice: 120,
      },
    ],
  },
];

const statusStyle = {
  Pending: "bg-orange-100 text-orange-700",
  Confirmed: "bg-blue-100 text-blue-700",
  Delivered: "bg-green-100 text-green-700",
  Cancelled: "bg-red-100 text-red-700",
};

const createEmptyItem = () => ({
  productId: "",
  quantity: 1,
  salePrice: "",
});

function OrdersPage() {
  const [orders, setOrders] = useState(initialOrders);

  const [isFormOpen, setIsFormOpen] = useState(false);
  const [selectedOrder, setSelectedOrder] = useState(null);

  const [customer, setCustomer] = useState("");
  const [phone, setPhone] = useState("");
  const [deliveryDate, setDeliveryDate] = useState("");
  const [orderItems, setOrderItems] = useState([
    createEmptyItem(),
  ]);
  const [formError, setFormError] = useState("");

  const totalOrders = orders.length;

  const pendingOrders = orders.filter(
    (order) => order.status === "Pending"
  ).length;

  const deliveredOrders = orders.filter(
    (order) => order.status === "Delivered"
  ).length;

  const orderTotal = orderItems.reduce((total, item) => {
    return (
      total +
      Number(item.quantity || 0) *
        Number(item.salePrice || 0)
    );
  }, 0);

  const openCreateForm = () => {
    setIsFormOpen(true);
    setSelectedOrder(null);
    setFormError("");
  };

  const closeCreateForm = () => {
    setIsFormOpen(false);
    setCustomer("");
    setPhone("");
    setDeliveryDate("");
    setOrderItems([createEmptyItem()]);
    setFormError("");
  };

  const handleItemChange = (index, field, value) => {
    setOrderItems((previous) =>
      previous.map((item, itemIndex) => {
        if (itemIndex !== index) return item;

        if (field === "productId") {
          const product = products.find(
            (product) => product.id === Number(value)
          );

          return {
            ...item,
            productId: value,
            salePrice: product ? String(product.mrp) : "",
          };
        }

        return {
          ...item,
          [field]: value,
        };
      })
    );
  };

  const addOrderItem = () => {
    setOrderItems((previous) => [
      ...previous,
      createEmptyItem(),
    ]);
  };

  const removeOrderItem = (index) => {
    setOrderItems((previous) =>
      previous.filter((_, itemIndex) => itemIndex !== index)
    );
  };

  const handleCreateOrder = (event) => {
    event.preventDefault();
    setFormError("");

    if (!customer.trim()) {
      setFormError("Please enter the customer's name.");
      return;
    }

    if (!/^\d{10}$/.test(phone)) {
      setFormError("Please enter a valid 10-digit phone number.");
      return;
    }

    if (!deliveryDate) {
      setFormError("Please select a delivery date.");
      return;
    }

    if (orderItems.length === 0) {
      setFormError("Please add at least one product.");
      return;
    }

    const preparedItems = [];

    for (const item of orderItems) {
      const product = products.find(
        (product) => product.id === Number(item.productId)
      );

      const quantity = Number(item.quantity);
      const salePrice = Number(item.salePrice);

      if (!product) {
        setFormError("Please select a product for every item.");
        return;
      }

      if (!Number.isInteger(quantity) || quantity <= 0) {
        setFormError(
          "Product quantities must be whole numbers greater than zero."
        );
        return;
      }

      if (
        !Number.isFinite(salePrice) ||
        salePrice <= 0 ||
        salePrice > product.mrp
      ) {
        setFormError(
          `Sale price for ${product.name} must be greater than zero and cannot exceed its MRP of ₹${product.mrp}.`
        );
        return;
      }

      preparedItems.push({
        product: product.name,
        packSize: product.packSize,
        quantity,
        mrp: product.mrp,
        salePrice,
      });
    }

    const amount = preparedItems.reduce(
      (total, item) =>
        total + item.quantity * item.salePrice,
      0
    );

    const newOrder = {
      id: `RS${1025 + orders.length - 4}`,
      customer: customer.trim(),
      phone,
      date: new Date(
        deliveryDate + "T00:00:00"
      ).toLocaleDateString("en-IN", {
        day: "2-digit",
        month: "short",
        year: "numeric",
      }),
      amount,
      status: "Pending",
      items: preparedItems,
    };

    setOrders((previous) => [newOrder, ...previous]);
    closeCreateForm();
  };

  const handleConfirmOrder = (orderId) => {
    setOrders((previous) =>
      previous.map((order) =>
        order.id === orderId
          ? { ...order, status: "Confirmed" }
          : order
      )
    );

    setSelectedOrder((previous) =>
      previous?.id === orderId
        ? { ...previous, status: "Confirmed" }
        : previous
    );
  };

  const handleCancelOrder = (orderId) => {
    setOrders((previous) =>
      previous.map((order) =>
        order.id === orderId
          ? { ...order, status: "Cancelled" }
          : order
      )
    );

    setSelectedOrder((previous) =>
      previous?.id === orderId
        ? { ...previous, status: "Cancelled" }
        : previous
    );
  };

  // NEW: Mark a confirmed order as delivered.
  const handleDeliverOrder = (orderId) => {
    setOrders((previous) =>
      previous.map((order) =>
        order.id === orderId
          ? { ...order, status: "Delivered" }
          : order
      )
    );

    setSelectedOrder((previous) =>
      previous?.id === orderId
        ? { ...previous, status: "Delivered" }
        : previous
    );
  };

  return (
    <SellerLayout>
      <div className="mx-auto max-w-6xl space-y-8">

        {/* Header */}
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-sm font-semibold text-[#D96B32]">
              SELLER WORKSPACE
            </p>

            <h1 className="mt-2 text-3xl font-bold text-[#173D30]">
              Orders
            </h1>

            <p className="mt-2 text-sm text-gray-600">
              View and manage your customer orders.
            </p>
          </div>

          <button
            type="button"
            onClick={openCreateForm}
            className="rounded-lg bg-[#173D30] px-5 py-3 text-sm font-semibold text-white hover:bg-[#245C43]"
          >
            + Create Order
          </button>
        </div>

        {/* Demo notice */}
        <p className="rounded-lg bg-amber-50 px-4 py-3 text-sm text-amber-800">
          Demo mode: Orders are stored temporarily in this page.
          Stock reservation and backend order processing are not
          connected yet.
        </p>

        {/* Create Order Form */}
        {isFormOpen && (
          <form
            onSubmit={handleCreateOrder}
            className="space-y-6 rounded-xl border border-[#EAE4D8] bg-white p-6 shadow-sm"
          >
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-xl font-bold text-[#173D30]">
                  Create New Order
                </h2>
                <p className="mt-1 text-sm text-gray-500">
                  Enter customer and product details.
                </p>
              </div>

              <button
                type="button"
                onClick={closeCreateForm}
                className="text-sm font-medium text-gray-500 hover:text-red-600"
              >
                Close
              </button>
            </div>

            {/* Customer Details */}
            <div className="grid gap-5 sm:grid-cols-2">
              <div>
                <label className="mb-2 block text-sm font-medium text-gray-700">
                  Customer Name *
                </label>

                <input
                  type="text"
                  value={customer}
                  onChange={(event) =>
                    setCustomer(event.target.value)
                  }
                  placeholder="Enter customer name"
                  className="w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-[#245C43]"
                  required
                />
              </div>

              <div>
                <label className="mb-2 block text-sm font-medium text-gray-700">
                  Customer Phone *
                </label>

                <input
                  type="tel"
                  inputMode="numeric"
                  maxLength={10}
                  value={phone}
                  onChange={(event) =>
                    setPhone(
                      event.target.value.replace(/\D/g, "").slice(0, 10)
                    )
                  }
                  placeholder="10-digit phone number"
                  className="w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-[#245C43]"
                  required
                />
              </div>

              <div>
                <label className="mb-2 block text-sm font-medium text-gray-700">
                  Delivery Date *
                </label>

                <input
                  type="date"
                  value={deliveryDate}
                  min={new Date().toLocaleDateString("en-CA")}
                  onChange={(event) =>
                    setDeliveryDate(event.target.value)
                  }
                  className="w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-[#245C43]"
                  required
                />
              </div>
            </div>

            {/* Product Items */}
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h3 className="font-semibold text-[#173D30]">
                  Order Items
                </h3>

                <button
                  type="button"
                  onClick={addOrderItem}
                  className="text-sm font-semibold text-[#245C43] hover:underline"
                >
                  + Add Another Product
                </button>
              </div>

              {orderItems.map((item, index) => {
                const selectedProduct = products.find(
                  (product) =>
                    product.id === Number(item.productId)
                );

                return (
                  <div
                    key={index}
                    className="grid gap-4 rounded-lg border border-[#EAE4D8] bg-[#FFFDF8] p-4 sm:grid-cols-2 lg:grid-cols-4"
                  >
                    <div className="sm:col-span-2 lg:col-span-1">
                      <label className="mb-2 block text-xs font-medium text-gray-600">
                        Product *
                      </label>

                      <select
                        value={item.productId}
                        onChange={(event) =>
                          handleItemChange(
                            index,
                            "productId",
                            event.target.value
                          )
                        }
                        className="w-full rounded-lg border border-gray-300 bg-white px-3 py-3 text-sm outline-none focus:border-[#245C43]"
                        required
                      >
                        <option value="">Select product</option>

                        {products.map((product) => (
                          <option
                            key={product.id}
                            value={product.id}
                          >
                            {product.name} ({product.packSize})
                          </option>
                        ))}
                      </select>
                    </div>

                    <div>
                      <label className="mb-2 block text-xs font-medium text-gray-600">
                        Quantity *
                      </label>

                      <input
                        type="number"
                        min="1"
                        step="1"
                        value={item.quantity}
                        onChange={(event) =>
                          handleItemChange(
                            index,
                            "quantity",
                            event.target.value
                          )
                        }
                        className="w-full rounded-lg border border-gray-300 px-3 py-3 text-sm outline-none focus:border-[#245C43]"
                        required
                      />
                    </div>

                    <div>
                      <label className="mb-2 block text-xs font-medium text-gray-600">
                        MRP per Pack
                      </label>

                      <input
                        type="text"
                        readOnly
                        value={
                          selectedProduct
                            ? `₹${selectedProduct.mrp}`
                            : "Select product"
                        }
                        className="w-full rounded-lg border border-gray-200 bg-gray-100 px-3 py-3 text-sm text-gray-600"
                      />
                    </div>

                    <div>
                      <label className="mb-2 block text-xs font-medium text-gray-600">
                        Sale Price per Pack *
                      </label>

                      <input
                        type="number"
                        min="1"
                        max={selectedProduct?.mrp}
                        step="1"
                        value={item.salePrice}
                        onChange={(event) =>
                          handleItemChange(
                            index,
                            "salePrice",
                            event.target.value
                          )
                        }
                        placeholder="Enter price"
                        className="w-full rounded-lg border border-gray-300 px-3 py-3 text-sm outline-none focus:border-[#245C43]"
                        required
                      />
                    </div>

                    {orderItems.length > 1 && (
                      <div className="sm:col-span-2 lg:col-span-4">
                        <button
                          type="button"
                          onClick={() => removeOrderItem(index)}
                          className="text-xs font-semibold text-red-600 hover:underline"
                        >
                          Remove this product
                        </button>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>

            {/* Order Total */}
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg bg-[#FFF8E9] p-4">
              <div>
                <p className="text-sm text-gray-600">
                  Total Order Amount
                </p>
                <p className="mt-1 text-xs text-gray-500">
                  Based on sale price × quantity
                </p>
              </div>

              <p className="text-2xl font-bold text-[#173D30]">
                ₹{orderTotal}
              </p>
            </div>

            {formError && (
              <p className="rounded-lg bg-red-50 p-3 text-sm text-red-600">
                {formError}
              </p>
            )}

            <div className="flex flex-col-reverse justify-end gap-3 sm:flex-row">
              <button
                type="button"
                onClick={closeCreateForm}
                className="rounded-lg border border-gray-200 px-5 py-3 text-sm font-semibold text-gray-600 hover:bg-gray-50"
              >
                Cancel
              </button>

              <button
                type="submit"
                className="rounded-lg bg-[#173D30] px-5 py-3 text-sm font-semibold text-white hover:bg-[#245C43]"
              >
                Create Order
              </button>
            </div>
          </form>
        )}

        {/* Summary Cards */}
        <div className="grid gap-4 sm:grid-cols-3">
          <div className="rounded-xl border border-[#EAE4D8] bg-white p-5">
            <p className="text-sm text-gray-500">Total Orders</p>
            <h2 className="mt-2 text-3xl font-bold text-[#173D30]">
              {totalOrders}
            </h2>
          </div>

          <div className="rounded-xl border border-[#EAE4D8] bg-white p-5">
            <p className="text-sm text-gray-500">Pending Orders</p>
            <h2 className="mt-2 text-3xl font-bold text-[#D96B32]">
              {pendingOrders}
            </h2>
          </div>

          <div className="rounded-xl border border-[#EAE4D8] bg-white p-5">
            <p className="text-sm text-gray-500">Delivered Orders</p>
            <h2 className="mt-2 text-3xl font-bold text-green-700">
              {deliveredOrders}
            </h2>
          </div>
        </div>

        {/* Orders Table */}
        <section className="rounded-xl border border-[#EAE4D8] bg-white p-5 shadow-sm">
          <h2 className="text-lg font-bold text-[#173D30]">
            All Orders
          </h2>

          <div className="mt-5 overflow-x-auto">
            <table className="w-full min-w-[950px] text-left text-sm">
              <thead>
                <tr className="border-b border-[#EAE4D8] text-gray-500">
                  <th className="pb-3 font-medium">Order ID</th>
                  <th className="pb-3 font-medium">Customer</th>
                  <th className="pb-3 font-medium">Items</th>
                  <th className="pb-3 font-medium">Delivery Date</th>
                  <th className="pb-3 font-medium">Amount</th>
                  <th className="pb-3 font-medium">Status</th>
                  <th className="pb-3 font-medium">Action</th>
                </tr>
              </thead>

              <tbody>
                {orders.map((order) => (
                  <tr
                    key={order.id}
                    className="border-b border-[#F1ECE3] last:border-0"
                  >
                    <td className="py-4 font-semibold text-[#245C43]">
                      #{order.id}
                    </td>

                    <td className="py-4">
                      <p className="font-medium text-[#173D30]">
                        {order.customer}
                      </p>
                      <p className="mt-1 text-xs text-gray-500">
                        {order.phone}
                      </p>
                    </td>

                    <td className="max-w-56 py-4 text-gray-600">
                      {order.items.map((item) => (
                        <p key={item.product}>
                          {item.product} × {item.quantity}
                        </p>
                      ))}
                    </td>

                    <td className="py-4 text-gray-600">
                      {order.date}
                    </td>

                    <td className="py-4 font-semibold text-[#173D30]">
                      ₹{order.amount}
                    </td>

                    <td className="py-4">
                      <span
                        className={`rounded-full px-3 py-1 text-xs font-semibold ${statusStyle[order.status]}`}
                      >
                        {order.status}
                      </span>
                    </td>

                    <td className="py-4">
                      <button
                        type="button"
                        onClick={() => setSelectedOrder(order)}
                        className="font-semibold text-[#245C43] hover:underline"
                      >
                        View Details
                      </button>
                    </td>
                  </tr>
                ))}

                {orders.length === 0 && (
                  <tr>
                    <td
                      colSpan="7"
                      className="py-10 text-center text-gray-500"
                    >
                      No orders available yet.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </section>

        {/* Order Details Modal */}
        {selectedOrder && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
            <div className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl bg-white p-6 shadow-xl">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <p className="text-sm font-semibold text-[#D96B32]">
                    ORDER DETAILS
                  </p>

                  <h2 className="mt-1 text-2xl font-bold text-[#173D30]">
                    #{selectedOrder.id}
                  </h2>
                </div>

                <button
                  type="button"
                  onClick={() => setSelectedOrder(null)}
                  className="text-sm font-medium text-gray-500 hover:text-red-600"
                >
                  Close
                </button>
              </div>

              <div className="mt-5 grid gap-4 rounded-xl bg-[#FFF8E9] p-4 sm:grid-cols-2">
                <div>
                  <p className="text-xs text-gray-500">Customer</p>
                  <p className="mt-1 font-semibold text-[#173D30]">
                    {selectedOrder.customer}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-gray-500">Phone</p>
                  <p className="mt-1 font-semibold text-[#173D30]">
                    {selectedOrder.phone}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-gray-500">Delivery Date</p>
                  <p className="mt-1 font-semibold text-[#173D30]">
                    {selectedOrder.date}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-gray-500">Order Status</p>
                  <span
                    className={`mt-1 inline-block rounded-full px-3 py-1 text-xs font-semibold ${statusStyle[selectedOrder.status]}`}
                  >
                    {selectedOrder.status}
                  </span>
                </div>
              </div>

              <h3 className="mt-6 font-bold text-[#173D30]">
                Products Ordered
              </h3>

              <div className="mt-3 overflow-x-auto">
                <table className="w-full min-w-[500px] text-left text-sm">
                  <thead>
                    <tr className="border-b border-[#EAE4D8] text-gray-500">
                      <th className="pb-3 font-medium">Product</th>
                      <th className="pb-3 font-medium">Qty</th>
                      <th className="pb-3 font-medium">MRP</th>
                      <th className="pb-3 font-medium">Sale Price</th>
                      <th className="pb-3 font-medium">Total</th>
                    </tr>
                  </thead>

                  <tbody>
                    {selectedOrder.items.map((item) => (
                      <tr
                        key={item.product}
                        className="border-b border-[#F1ECE3]"
                      >
                        <td className="py-3">
                          <p className="font-medium text-[#173D30]">
                            {item.product}
                          </p>
                          <p className="text-xs text-gray-500">
                            {item.packSize}
                          </p>
                        </td>

                        <td className="py-3 text-gray-600">
                          {item.quantity}
                        </td>

                        <td className="py-3 text-gray-600">
                          ₹{item.mrp}
                        </td>

                        <td className="py-3 text-gray-600">
                          ₹{item.salePrice}
                        </td>

                        <td className="py-3 font-semibold text-[#173D30]">
                          ₹{item.quantity * item.salePrice}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="mt-5 flex items-center justify-between rounded-lg bg-[#FFF8E9] p-4">
                <p className="font-semibold text-[#173D30]">
                  Order Total
                </p>

                <p className="text-xl font-bold text-[#173D30]">
                  ₹{selectedOrder.amount}
                </p>
              </div>

              <div className="mt-6 flex flex-wrap justify-end gap-3">
                {selectedOrder.status === "Pending" && (
                  <>
                    <button
                      type="button"
                      onClick={() =>
                        handleCancelOrder(selectedOrder.id)
                      }
                      className="rounded-lg border border-red-200 px-5 py-3 text-sm font-semibold text-red-600 hover:bg-red-50"
                    >
                      Cancel Order
                    </button>

                    <button
                      type="button"
                      onClick={() =>
                        handleConfirmOrder(selectedOrder.id)
                      }
                      className="rounded-lg bg-[#173D30] px-5 py-3 text-sm font-semibold text-white hover:bg-[#245C43]"
                    >
                      Confirm Order
                    </button>
                  </>
                )}

                {/* NEW: Only confirmed orders can be marked delivered. */}
                {selectedOrder.status === "Confirmed" && (
                  <button
                    type="button"
                    onClick={() =>
                      handleDeliverOrder(selectedOrder.id)
                    }
                    className="rounded-lg bg-green-700 px-5 py-3 text-sm font-semibold text-white hover:bg-green-800"
                  >
                    Mark as Delivered
                  </button>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </SellerLayout>
  );
}

export default OrdersPage;
