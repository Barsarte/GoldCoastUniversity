
document.addEventListener("DOMContentLoaded", function () {

    const regionSelect = document.getElementById("region");
    const citySelect = document.getElementById("city");

    if (!regionSelect || !citySelect) return;

    function fillSelect(select, items, placeholder) {
        select.innerHTML = "";

        const defaultOption = new Option(placeholder, "");
        defaultOption.disabled = true;
        defaultOption.selected = true;

        select.add(defaultOption);

        items.forEach(function (item) {
            select.add(new Option(item, item));
        });
    }

    let locations = [];

    fillSelect(regionSelect, [], "Loading regions...");
    fillSelect(citySelect, [], "Select a region first");

    citySelect.disabled = true;

    fetch("/static/data/Regions-Cities.json")
        .then(function (response) {
            if (!response.ok) {
                throw new Error("Could not load location data");
            }

            return response.json();
        })
        .then(function (data) {

            if (!Array.isArray(data) || data.some(function (location) {
                return !location ||
                    typeof location.region !== "string" ||
                    !Array.isArray(location.cities);
            })) {
                throw new Error("Invalid location data format");
            }

            locations = data;

            fillSelect(
                regionSelect,
                locations.map(function (location) {
                    return location.region;
                }),
                "Select Region"
            );

        })
        .catch(function (error) {

            console.error("Location loading error:", error);

            fillSelect(
                regionSelect,
                [],
                "Could not load regions"
            );

        });

    regionSelect.addEventListener("change", function () {

        const selectedLocation = locations.find(function (location) {
            return location.region === regionSelect.value;
        });

        const cities = selectedLocation ? selectedLocation.cities : [];

        fillSelect(
            citySelect,
            cities,
            "Select City / Town"
        );

        citySelect.disabled = cities.length === 0;

    });

});
