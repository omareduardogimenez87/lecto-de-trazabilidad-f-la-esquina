// Los archivos de data/ tienen que viajar con las funciones de Vercel.
export default { reactStrictMode: true, outputFileTracingIncludes: { "/api/asistente": ["./data/**"], "/api/precio": ["./data/**"] } };
