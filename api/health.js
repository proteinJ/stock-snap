// Vercel 서버리스 함수: GET /api/health
module.exports = (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  res.status(200).json({
    status: 'ok',
    version: process.env.VERCEL_GIT_COMMIT_SHA || 'dev',
    time: new Date().toISOString(),
  });
};
