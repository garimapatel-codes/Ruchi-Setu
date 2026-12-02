
import { Link } from 'react-router-dom';

function SellerDashboard() {
  const stats = [
    {
      title: 'Total Products',
      value: '12',
      note: 'Products in your catalogue',
      icon: '📦',
    },
    {
      title: 'Available Stock',
      value: '248',
      note: 'Jars currently available',
      icon: '🫙',
    },
    {
      title: 'Pending Orders',
      value: '5',
      note: 'Orders awaiting action',
      icon: '🛒',
    },
    {
      title: 'Total Orders',
      value: '36',
      note: 'Orders received so far',
      icon: '📋',
    },
  ];

  const recentOrders = [
    {
      id: '#RS1024',
      customer: 'Ananya Sharma',
      product: 'Homemade Mango Pickle',
      date: '02 Dec 2026',
      status: 'Pending',
    },
    {
      id: '#RS1023',
      customer: 'Rahul Mehta',
      product: 'Lemon Pickle',
      date: '01 Dec 2026',
      status: 'Confirmed',
    },
    {
      id: '#RS1022',
      customer: 'Priya Nair',
      product: 'Mixed Vegetable Pickle',
      date: '01 Dec 2026',
      status: 'Delivered',
    },
  ];

  const lowStockItems = [
    { name: 'Lemon Pickle', stock: 8 },
    { name: 'Garlic Pickle', stock: 5 },
    { name: 'Mango Pickle', stock: 12 },
  ];

  const navLinks = [
    { label: 'Dashboard', path: '/seller', icon: '▦' },
    { label: 'My Profile', path: '/seller/profile', icon: '♙' },
    { label: 'Products', path: '/seller/products', icon: '□' },
    { label: 'Stock', path: '/seller/stock', icon: '▤' },
    { label: 'Orders', path: '/seller/orders', icon: '☷' },
  ];

  return (
    <div className="min-h-screen bg-[#FFF8E9] md:flex">

      {/* Sidebar */}
      <aside className="w-full bg-[#173D30] px-6 py-6 text-white md:min-h-screen md:w-64 md:shrink-0">

        <Link to="/" className="text-2xl font-bold">
          Ruchi<span className="text-[#F4A340]">-Setu</span>
        </Link>

        <p className="mt-2 text-xs text-white/60">
          SELLER WORKSPACE
        </p>

        <nav className="mt-10 flex gap-2 overflow-x-auto md:flex-col">
          {navLinks.map((item) => (
            <Link
              key={item.label}
              to={item.path}
              className={`flex shrink-0 items-center gap-3 rounded-lg px-4 py-3 text-sm transition ${
                item.label === 'Dashboard'
                  ? 'bg-[#F4A340] font-semibold text-[#173D30]'
                  : 'text-white/80 hover:bg-white/10 hover:text-white'
              }`}
            >
              <span className="text-lg">{item.icon}</span>
              {item.label}
            </Link>
          ))}
        </nav>

        <div className="mt-10 border-t border-white/15 pt-6">
          <Link
            to="/"
            className="text-sm text-white/70 hover:text-[#F4A340]"
          >
            ← Back to Homepage
          </Link>
        </div>
      </aside>

      {/* Main Content */}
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
              Products that may need restocking.
            </p>

            <div className="mt-5 space-y-5">
              {lowStockItems.map((item) => (
                <div key={item.name}>
                  <div className="flex justify-between gap-3 text-sm">
                    <span className="font-medium text-[#173D30]">
                      {item.name}
                    </span>
                    <span className="font-semibold text-[#D96B32]">
                      {item.stock} jars left
                    </span>
                  </div>

                  <div className="mt-2 h-2 overflow-hidden rounded-full bg-[#F1ECE3]">
                    <div
                      className="h-full rounded-full bg-[#D96B32]"
                      style={{
                        width: `${Math.min(item.stock * 5, 100)}%`,
                      }}
                    />
                  </div>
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
    </div>
  );
}

export default SellerDashboard;
