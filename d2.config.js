/** @type {import('@dhis2/cli-app-scripts').D2Config} */
const config = {
    type: 'app',
    // The app key matches the repo name (reference-tool-conventions,
    // NAMING.md). It changed from Dashboard-Pruner-Tool in 1.1.0; never
    // change it again: user roles grant access to the app by its key.
    name: 'tool-dashboard-pruner',
    title: 'Dashboard Pruner Tool',
    description:
        'Find and delete dashboards that are empty or have not been viewed in a year',
    author: {
        name: 'HISP Centre - University of Oslo',
        email: 'dev@dhis2.org',
    },
    minDHIS2Version: '2.40',

    entryPoints: {
        app: './src/App.tsx',
    },

    viteConfigExtensions: './viteConfigExtensions.mts',
}

module.exports = config
