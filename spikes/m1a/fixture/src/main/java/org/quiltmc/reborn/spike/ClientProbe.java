/* SPDX-License-Identifier: Apache-2.0 */
package org.quiltmc.reborn.spike;

import java.util.Objects;
import java.util.concurrent.TimeUnit;

import net.fabricmc.api.ClientModInitializer;
import net.minecraft.SharedConstants;
import net.minecraft.client.Minecraft;

public final class ClientProbe implements ClientModInitializer {
	@Override
	public void onInitializeClient() {
		String version = SharedConstants.getCurrentVersion().id();
		if (!version.equals("26.3")) {
			throw new IllegalStateException("Expected Minecraft 26.3, got " + version);
		}
		System.out.println("M1A_CLIENT_ENTRYPOINT_OK minecraft=" + version);
		if (Boolean.getBoolean("qsl.reborn.m1a.autoStop")) {
			Thread.ofVirtual().name("m1a-client-probe").start(ClientProbe::stopWhenReady);
		}
	}

	private static void stopWhenReady() {
		try {
			var minecraft = Objects.requireNonNull(Minecraft.getInstance());
			while (!minecraft.submit(() -> {
				if (!minecraft.isGameLoadFinished()) {
					return false;
				}
				System.out.println("M1A_CLIENT_READY renderThread=" + Thread.currentThread().getName());
				minecraft.stop();
				return true;
			}).get(100, TimeUnit.SECONDS)) {
				Thread.sleep(250);
			}
		} catch (Exception error) {
			System.err.println("M1A_CLIENT_PROBE_FAILED");
			error.printStackTrace();
		}
	}
}
