
import { NavLink, Link } from "react-router-dom";
import { logout } from "../api";

const navigation = [
  { name: "Dashboard", path: "/seller", icon: "▦" },
  { name: "My Profile", path: "/seller/profile", icon: "♙" },
  { name: "Products", path: "/seller/products", icon: "□" },
  { name: "Stock", path: "/seller/stock", icon: "▤" },
  { name: "Orders", path: "/seller/orders", icon: "☷" },
  { name: "Labels", path: "/seller/labels", icon: "▧" },
  { name: "Assistant", path: "/seller/assistant", icon: "✉" },
];

export default function SellerLayout({ children }) {
  return (
    <div className="flex min-h-screen bg-[#FFF8E9]">
      {/* Sidebar */}
      <aside className="flex w-64 shrink-0 flex-col bg-[#173D30] px-5 py-7 text-white">
        <div className="mb-12">
          <h1 className="text-2xl font-bold">
            Ruchi-<span className="text-[#F4A340]">Setu</span>
          </h1>
          <p className="mt-2 text-xs tracking-wide text-green-200">
            SELLER WORKSPACE
          </p>
        </div>

        <nav className="flex-1 space-y-3">
        
          {navigation.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              end={item.path === "/seller"}
              className={({ isActive }) =>
                `flex items-center gap-4 rounded-xl px-4 py-4 transition ${isActive
                  ? "bg-[#F4A340] font-semibold text-[#173D30]"
                  : "text-green-100 hover:bg-[#245C43]"
                }`
              }
            >
              <span className="text-lg">{item.icon}</span>
              {item.name}
            </NavLink>
          ))}
        </nav>

        <div className="mt-8 border-t border-green-800 pt-6">
          <Link
            to="/"
            className="text-sm text-green-200 hover:text-white"
          >
            ← Back to Homepage
          </Link>
          <button
            type="button"
            onClick={logout}
            className="mt-4 block text-sm text-green-200 hover:text-white"
          >
            Log out
          </button>
        </div>
      </aside>

      {/* Page Content */}
      <main className="min-w-0 flex-1 p-6 sm:p-8 lg:p-12">
        {children}
      </main>
    </div>
  );
}
