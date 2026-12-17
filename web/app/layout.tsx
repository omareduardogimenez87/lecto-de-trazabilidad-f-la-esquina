export const metadata = { title: "Compa IA · Farmacia La Esquina", description: "App interna Sucursal Mitre" };
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es"><body style={{ fontFamily: "system-ui, sans-serif", margin: 0, background: "#faf7fb", color: "#2b2233" }}>
      <main style={{ maxWidth: 560, margin: "0 auto", padding: 16 }}>{children}</main>
    </body></html>
  );
}
