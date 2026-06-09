async function api(url, options = {}) {
  try {
    const res = await fetch(url, {
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      ...options
    });

    return await res.json();
  } catch (err) {
    console.error(err);
    alert("Network error");
    return null;
  }
}