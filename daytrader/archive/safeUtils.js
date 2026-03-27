/**
 * Safe utility functions for trading bot
 * Prevents crashes from undefined/null values
 */

function safeToFixed(value, decimals = 2) {
    if (value === undefined || value === null || isNaN(value)) {
        return '0.' + '0'.repeat(decimals);
    }
    const num = Number(value);
    if (isNaN(num) || !isFinite(num)) {
        return '0.' + '0'.repeat(decimals);
    }
    return num.toFixed(decimals);
}

function safeNumber(value, defaultValue = 0) {
    if (value === undefined || value === null) return defaultValue;
    const num = Number(value);
    return isNaN(num) ? defaultValue : num;
}

function safePercent(value, decimals = 2) {
    if (value === undefined || value === null || isNaN(value)) {
        return '0.' + '0'.repeat(decimals) + '%';
    }
    const num = Number(value);
    if (isNaN(num) || !isFinite(num)) {
        return '0.' + '0'.repeat(decimals) + '%';
    }
    return num.toFixed(decimals) + '%';
}

function safeString(value, defaultValue = '') {
    if (value === undefined || value === null) return defaultValue;
    return String(value);
}

function safeDivide(numerator, denominator, defaultValue = 0) {
    const num = safeNumber(numerator);
    const denom = safeNumber(denominator);
    if (denom === 0) return defaultValue;
    return num / denom;
}

module.exports = {
    safeToFixed,
    safeNumber,
    safePercent,
    safeString,
    safeDivide
};