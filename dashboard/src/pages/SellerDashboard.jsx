
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api, formatDate, ORDER_STATUS } from '../api';
import SellerLayout from "../components/SellerLayout";

function SellerDashboard() {
  const [products, setProducts] = useState([]);
  const [stock, setStock] = useState([]);
  const [levels, setLevels] = useState([]);
  const [orders, setOrders] = useState([]);
  const [loadError, setLoadError] = useState('');

  useEffect(() => {
    Promise.all([
      api('/api/products'),
      api('/api/stock'),
      api('/api/orders'),
      api('/api/stock/levels'),
    ])
      .then(([productList, stockList, orderList, levelList]) => {
        setProducts(productList);
        setStock(stockList);
        setOrders(orderList);
        setLevels(levelList);
      })
      .catch((error) => setLoadError(error.message));
  }, []);

  const pageStatus = (order) => ORDER_STATUS[order.status] || order.status;
  // Orders still needing the seller: not yet approved, delivered or cancelled.
  const pendingCount = orders.filter((o) =>
    ['awaiting_buyer_phone', 'awaiting_confirm', 'short', 'label_pending'].includes(o.status)
  ).length;

  const stats = [
    {
      title: 'Total Products',
      value: String(products.length),
      note: 'Products in your catalogue',
      icon: '📦',
    },
    {
      title: 'Available Stock',
      value: String(stock.reduce((total, batch) => total + batch.qty_left, 0)),
      note: 'Jars currently available',
      icon: '🫙',
    },
    {
      title: 'Pending Orders',
      value: String(pendingCount),
      note: 'Orders awaiting action',
      icon: '🛒',
    },
    {
      title: 'Total Orders',
      value: String(orders.length),
      note: 'Orders received so far',
      icon: '📋',
    },
  ];

  const recentOrders = [...orders]
    .sort((a, b) => b.id - a.id)
    .slice(0, 5)
    .map((order) => ({
      id: `#${order.id}`,
      customer: order.buyer_name || 'Unknown buyer',
      product: order.items.map((item) => item.product).join(', '),
      date: formatDate(order.delivery_date),
      status: pageStatus(order),
    }));

  // Packs below their low-stock level first, then the lowest others (4 shown).
  const lowStockItems = [...levels]
    .sort((a, b) => (b.low - a.low) || (a.sellable - b.sellable))
    .slice(0, 4)
    .map((l) => ({
      name: `${l.product} · ${l.pack}`,
      stock: l.sellable,
      level: l.alert_below,
      low: l.low,
    }));
  const lowCount = levels.filter((l) => l.low).length;

  return (
    <SellerLayout>
      <main className="min-w-0 flex-1 px-5 py-8 md:px-10">

        {/* Header */}
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-sm font-medium text-[#D96B32]">
              SELLER DASHBOARD
            </p>

            <h1 className="mt-2 text-3xl font-bold text-[#173D30]">
              Welcome back!
            </h1>

            <p className="mt-2 text-sm text-gray-600">
              Here's what's happening with your business today.
            </p>
            {loadError && (
              <p className="mt-2 text-sm text-red-600">{loadError}</p>
            )}
          </div>

          <Link
            to="/seller/products"
            className="rounded-lg bg-[#173D30] px-5 py-3 text-sm font-semibold text-white transition hover:bg-[#245C43]"
          >
            + Add Product
          </Link>
        </div>

        {/* Overview Cards */}
        <section className="mt-9">
          <h2 className="mb-4 text-lg font-bold text-[#173D30]">
            Business Overview
          </h2>

          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {stats.map((stat) => (
              <div
                key={stat.title}
                className="rounded-xl border border-[#EAE4D8] bg-white p-5 shadow-sm"
              >
                <div className="flex items-center justify-between">
                  <p className="text-sm text-gray-600">
                    {stat.title}
                  </p>
                  <span className="text-2xl">{stat.icon}</span>
                </div>

                <h3 className="mt-4 text-3xl font-bold text-[#173D30]">
                  {stat.value}
                </h3>

                <p className="mt-2 text-xs text-gray-500">
                  {stat.note}
                </p>
              </div>
            ))}
          </div>
        </section>

        {/* Orders and Stock */}
        <section className="mt-10 grid gap-6 xl:grid-cols-3">

          {/* Recent Orders */}
          <div className="rounded-xl border border-[#EAE4D8] bg-white p-5 shadow-sm xl:col-span-2">

            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 className="text-lg font-bold text-[#173D30]">
                Recent Orders
              </h2>

              <Link
                to="/seller/orders"
                className="text-sm font-semibold text-[#245C43] hover:underline"
              >
                View all →
              </Link>
            </div>

            <div className="mt-5 overflow-x-auto">
              <table className="w-full min-w-[520px] text-left text-sm">
                <thead>
                  <tr className="border-b border-[#EAE4D8] text-gray-500">
                    <th className="pb-3 font-medium">Order</th>
                    <th className="pb-3 font-medium">Customer</th>
                    <th className="pb-3 font-medium">Date</th>
                    <th className="pb-3 font-medium">Status</th>
                  </tr>
                </thead>

                <tbody>
                  {recentOrders.map((order) => (
                    <tr
                      key={order.id}
                      className="border-b border-[#F1ECE3] last:border-0"
                    >
                      <td className="py-4 font-semibold text-[#173D30]">
                        {order.id}
                        <p className="mt-1 text-xs font-normal text-gray-500">
                          {order.product}
                        </p>
                      </td>

                      <td className="py-4 text-gray-600">
                        {order.customer}
                      </td>

                      <td className="py-4 text-gray-600">
                        {order.date}
                      </td>

                      <td className="py-4">
                        <span
                          className={`rounded-full px-3 py-1 text-xs font-semibold ${
                            order.status === 'Pending'
                              ? 'bg-orange-100 text-orange-700'
                              : order.status === 'Confirmed'
                                ? 'bg-blue-100 text-blue-700'
                                : 'bg-green-100 text-green-700'
                          }`}
                        >
                          {order.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Low Stock */}
          <div className="rounded-xl border border-[#EAE4D8] bg-white p-5 shadow-sm">

            <div className="flex items-center justify-between gap-2">
              <h2 className="text-lg font-bold text-[#173D30]">
                Low Stock Alert
              </h2>
              <span className="text-xl">⚠️</span>
            </div>

            <p className="mt-2 text-sm text-gray-500">
              {lowCount
                ? `${lowCount} pack${lowCount === 1 ? '' : 's'} below the alert level.`
                : 'Every pack is above its alert level.'}
            </p>

            <div className="mt-5 space-y-5">
              {lowStockItems.map((item) => (
                <div key={item.name}>
                  <div className="flex justify-between gap-3 text-sm">
                    <span className="font-medium text-[#173D30]">
                      {item.name}
                    </span>
                    <span className={`font-semibold ${item.low ? 'text-[#D96B32]' : 'text-[#245C43]'}`}>
                      {item.stock} left{item.low ? ' ⚠️' : ''}
                    </span>
                  </div>

                  <div className="mt-2 h-2 overflow-hidden rounded-full bg-[#F1ECE3]">
                    <div
                      className={`h-full rounded-full ${item.low ? 'bg-[#D96B32]' : 'bg-[#245C43]'}`}
                      style={{
                        width: `${Math.min((item.stock / Math.max(item.level * 2, 1)) * 100, 100)}%`,
                      }}
                    />
                  </div>
                  <p className="mt-1 text-xs text-gray-500">Alert below {item.level}</p>
                </div>
              ))}
            </div>

            <Link
              to="/seller/stock"
              className="mt-7 block text-sm font-semibold text-[#245C43] hover:underline"
            >
              Manage Stock →
            </Link>
          </div>
        </section>

        {/* Quick Actions */}
        <section className="mt-10">
          <h2 className="mb-4 text-lg font-bold text-[#173D30]">
            Quick Actions
          </h2>

          <div className="grid gap-4 sm:grid-cols-3">
            <Link
              to="/seller/products"
              className="rounded-xl border border-[#EAE4D8] bg-white p-5 transition hover:border-[#245C43] hover:shadow-sm"
            >
              <span className="text-2xl">📦</span>
              <h3 className="mt-3 font-bold text-[#173D30]">
                Manage Products
              </h3>
              <p className="mt-1 text-sm text-gray-500">
                Add or update your products.
              </p>
            </Link>

            <Link
              to="/seller/stock"
              className="rounded-xl border border-[#EAE4D8] bg-white p-5 transition hover:border-[#245C43] hover:shadow-sm"
            >
              <span className="text-2xl">🫙</span>
              <h3 className="mt-3 font-bold text-[#173D30]">
                Update Stock
              </h3>
              <p className="mt-1 text-sm text-gray-500">
                Keep track of your batches.
              </p>
            </Link>

            <Link
              to="/seller/orders"
              className="rounded-xl border border-[#EAE4D8] bg-white p-5 transition hover:border-[#245C43] hover:shadow-sm"
            >
              <span className="text-2xl">🛒</span>
              <h3 className="mt-3 font-bold text-[#173D30]">
                View Orders
              </h3>
              <p className="mt-1 text-sm text-gray-500">
                Review and manage customer orders.
              </p>
            </Link>
          </div>
        </section>

        <p className="mt-12 text-center text-xs text-gray-500">
          © 2026 Ruchi-Setu. All rights reserved.
        </p>

      </main>
    </SellerLayout>
  );
}

export default SellerDashboard;
