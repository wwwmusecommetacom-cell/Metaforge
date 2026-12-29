// Wave 39 Hardhat config — TESTNET ONLY (Sepolia + Base Sepolia).
// PRIVATE_KEY comes from env only; never commit or log it.
// No mainnet network is defined on purpose.
require("@nomicfoundation/hardhat-toolbox");

const pk = process.env.PRIVATE_KEY;
const accounts = pk ? [pk] : [];

module.exports = {
  solidity: "0.8.24",
  paths: { tests: "./test-hardhat" },
  networks: {
    sepolia: {
      url: process.env.SEPOLIA_RPC_URL || "https://ethereum-sepolia-rpc.publicnode.com",
      chainId: 11155111,
      accounts,
    },
    baseSepolia: {
      url: process.env.BASE_SEPOLIA_RPC_URL || "https://sepolia.base.org",
      chainId: 84532,
      accounts,
    },
    // Monad testnet (monad-developers/hardhat-monad, MIT): chain 10143.
    // Faucet: https://faucet.monad.xyz (testnet MON, no value)
    polygonAmoy: {
      url: process.env.POLYGON_AMOY_RPC_URL || "https://polygon-amoy-bor-rpc.publicnode.com",
      chainId: 80002,
      accounts,
    },
    monadTestnet: {
      url: process.env.MONAD_TESTNET_RPC_URL || "https://testnet-rpc.monad.xyz",
      chainId: 10143,
      accounts,
    },
  },
};
