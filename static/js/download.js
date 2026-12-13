async function downloadPoster() {
    const poster = document.getElementById("poster");
    const button = document.getElementById("download-btn");

    button.disabled = true;
    button.textContent = "Generating...";

    try {
        await document.fonts.ready;

        const canvas = await html2canvas(poster, {
            scale: 2,
            useCORS: true,
            backgroundColor: "#f8f6f1"
        });

        const link = document.createElement("a");

        link.download = `CEV_Times_${poster.dataset.date}.png`;
        link.href = canvas.toDataURL("image/png");

        link.click();

    } catch (error) {
        console.error("Download failed:", error);
        alert("Failed to download the poster.");

    } finally {
        button.disabled = false;
        button.textContent = "Download PNG";
    }
}